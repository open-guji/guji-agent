#!/usr/bin/env python3
"""Open-Guji 原生审阅页发布、转换与读回工具（替代 Claude Artifact publish_files + db_list）。

配合 data.open-guji.com（guji-workspace-data v0.2.1+）使用：
- 所有原 Claude Artifact 审阅页（guji-manager 18 套模板 + cluster-judge）均无缝兼容；
- 若输入 HTML 仍只含 `claude.use("db")`，publish 时自动注入同源 Open-Guji DB 适配层；
- 页面托管在私有 R2 桶（BACKUP_PRIV），浏览器凭 HMAC 签名链接打开并同源直存后台（零 D1 写费、无原始令牌暴露）；
- 发布后自动做一次「真库写测试条 → 读回核验 → 删除清理」自测，确保用户点选必能存上。

用法：
  python3 review_host.py publish page.html --slug kx-v04-rare-1225 --coll kx_v04_rare_1225 [--ttl-days 30]
  python3 review_host.py pull --coll kx_v04_rare_1225 --out-dir ./res [--jsonl ./all.jsonl]
  python3 review_host.py test-signed --url "https://data.open-guji.com/review/..."

环境变量：
  GUJI_DATA_URL        缺省 https://data.open-guji.com
  GUJI_DATA_TOKEN      上传/签发/写删（main 或 exp 角色）
  GUJI_DATA_TOKEN_READ 读回（read/exp/main 均可）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DEFAULT = "https://data.open-guji.com"

# 注入到旧版 Claude Artifact HTML 中的极简 Open-Guji DB 垫片（伪装成 window.claude.use("db")）
SHIM_SCRIPT = """<script data-openguji-db-shim="1">
(function(){
  var m=/^\\/review\\/([A-Za-z0-9][A-Za-z0-9_-]{1,79})\\/?$/.exec(location.pathname);
  var sp=new URLSearchParams(location.search);
  var slug=sp.get("slug")||(m&&m[1])||"",coll=sp.get("coll")||"",exp=sp.get("exp")||"",sig=sp.get("sig")||"";
  if(!slug||!coll||!exp||!sig)return;
  var qs="?slug="+encodeURIComponent(slug)+"&exp="+encodeURIComponent(exp)+"&sig="+encodeURIComponent(sig);
  async function req(method,path,body){
    var r=await fetch(path+qs,{method:method,headers:body!==undefined?{"content-type":"application/json"}:undefined,body:body!==undefined?JSON.stringify(body):undefined,credentials:"omit"});
    if(!r.ok)throw new Error("HTTP "+r.status);
    return r.json();
  }
  function wrap(id,d){return {id:id,exists:d!=null,data:function(){return d;}};}
  var db={
    doc:function(p){
      var i=p.indexOf("/"),rawId=i>0?p.slice(i+1):p;
      var id=rawId.replace(/[^A-Za-z0-9_.-]/g,"_");
      var u="/v1/review-docs/"+encodeURIComponent(coll)+"/"+encodeURIComponent(id);
      return {
        set:function(doc){return req("PUT",u,doc);},
        get:async function(){var r=await req("GET",u);return wrap(rawId,r.exists?r.data:null);},
        delete:function(){return req("DELETE",u);}
      };
    },
    collection:function(_c){
      var u="/v1/review-docs/"+encodeURIComponent(coll);
      return {
        get:async function(){var r=await req("GET",u);return {docs:(r.docs||[]).map(function(x){return wrap(x.id,x.data);})};},
        doc:function(id){return db.doc(_c+"/"+id);}
      };
    }
  };
  var orig=window.claude;
  window.claude=Object.assign({},orig||{},{
    use:async function(cap){
      if(cap==="db")return db;
      if(orig&&typeof orig.use==="function")return orig.use(cap);
      throw new Error("unsupported capability: "+cap);
    }
  });
})();
</script>"""


def inject_shim(html: str, coll: str) -> str:
    """确保任何审阅页 HTML 在独立浏览器 /review/<slug> 打开时标准模式渲染、移动适配，且自动走 Open-Guji 后台。"""
    head_prefix = ""
    low = html[:1024].lower()
    if "<!doctype" not in low:
        head_prefix += "<!doctype html>\n"
    if "charset=" not in low:
        head_prefix += '<meta charset="utf-8">\n'
    if 'name="viewport"' not in low and "name='viewport'" not in low:
        head_prefix += '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
    if head_prefix:
        html = head_prefix + html
    if 'data-openguji-db-shim="1"' in html or "function openGujiDB()" in html:
        return html
    # 插在第一个 <script 之前，或 </body> 之前
    idx = html.lower().find("<script")
    if idx >= 0:
        return html[:idx] + SHIM_SCRIPT + "\n" + html[idx:]
    return html + "\n" + SHIM_SCRIPT


def _req(method: str, url: str, *, token: str | None = None, body: bytes | None = None, content_type: str | None = None) -> tuple[int, bytes]:
    headers = {"User-Agent": "guji-review-host/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def self_test_signed(signed_url: str) -> None:
    """发页前在真后台做一次：打开页面(200) → 写测试文档 → 读回核验 → 删除清理。"""
    p = urllib.parse.urlparse(signed_url)
    qs = urllib.parse.parse_qs(p.query)
    m = re.match(r"^/review/([A-Za-z0-9][A-Za-z0-9_-]{1,79})/?$", p.path)
    if not m:
        raise SystemExit(f"签名链接路径不对：{signed_url}")
    slug = m.group(1)
    coll = (qs.get("coll") or [""])[0]
    exp = (qs.get("exp") or [""])[0]
    sig = (qs.get("sig") or [""])[0]
    origin = f"{p.scheme}://{p.netloc}"

    st, html_bytes = _req("GET", signed_url)
    if st != 200 or not html_bytes:
        raise SystemExit(f"自测失败：GET 页面回 {st}")

    test_id = f"__selftest_{int(time.time())}"
    q = urllib.parse.urlencode({"slug": slug, "exp": exp, "sig": sig})
    doc_url = f"{origin}/v1/review-docs/{urllib.parse.quote(coll)}/{test_id}?{q}"
    probe = {"_selftest": True, "at": int(time.time() * 1000)}

    st, raw = _req("PUT", doc_url, body=json.dumps(probe).encode("utf-8"), content_type="application/json")
    if st != 200:
        raise SystemExit(f"自测失败：PUT 写测试条回 {st}: {raw.decode('utf-8', 'ignore')[:300]}")

    st, raw = _req("GET", doc_url)
    got = json.loads(raw.decode("utf-8")) if st == 200 else {}
    if st != 200 or not got.get("exists") or (got.get("data") or {}).get("at") != probe["at"]:
        raise SystemExit(f"自测失败：GET 读回不符 ({st}): {raw.decode('utf-8', 'ignore')[:300]}")

    st, raw = _req("DELETE", doc_url)
    if st != 200:
        raise SystemExit(f"自测失败：DELETE 清理回 {st}: {raw.decode('utf-8', 'ignore')[:300]}")

    print(f"SELF_TEST_OK: page={len(html_bytes)}B, put+readback+delete verified on {origin} (coll={coll})")


def cmd_publish(args: argparse.Namespace) -> None:
    base = (os.environ.get("GUJI_DATA_URL") or BASE_DEFAULT).rstrip("/")
    tok = os.environ.get("GUJI_DATA_TOKEN") or os.environ.get("GUJI_DATA_TOKEN_PROD") or ""
    if not tok:
        raise SystemExit("缺少写入令牌 GUJI_DATA_TOKEN（main 或 exp 角色）")

    html = Path(args.html).read_text(encoding="utf-8")
    if not args.no_shim:
        html = inject_shim(html, args.coll)

    st, raw = _req("PUT", f"{base}/v1/review-pages/{urllib.parse.quote(args.slug)}", token=tok, body=html.encode("utf-8"), content_type="text/html; charset=utf-8")
    if st != 200:
        raise SystemExit(f"上传 HTML 失败 ({st}): {raw.decode('utf-8', 'ignore')[:400]}")
    put_res = json.loads(raw.decode("utf-8"))
    print(f"UPLOADED: slug={put_res['slug']} bytes={put_res['bytes']}")

    ttl_sec = int(args.ttl_days * 86400)
    st, raw = _req(
        "POST",
        f"{base}/v1/review-pages/{urllib.parse.quote(args.slug)}/sign",
        token=tok,
        body=json.dumps({"coll": args.coll, "ttl_sec": ttl_sec}).encode("utf-8"),
        content_type="application/json",
    )
    if st != 200:
        raise SystemExit(f"签发链接失败 ({st}): {raw.decode('utf-8', 'ignore')[:400]}")
    sign_res = json.loads(raw.decode("utf-8"))
    url = sign_res["url"]

    if not args.skip_selftest:
        self_test_signed(url)

    print(f"URL: {url}")


def cmd_pull(args: argparse.Namespace) -> None:
    base = (os.environ.get("GUJI_DATA_URL") or BASE_DEFAULT).rstrip("/")
    tok = os.environ.get("GUJI_DATA_TOKEN_READ") or os.environ.get("GUJI_DATA_TOKEN") or ""
    if not tok:
        raise SystemExit("缺少读令牌 GUJI_DATA_TOKEN_READ")

    st, raw = _req("GET", f"{base}/v1/review-docs/{urllib.parse.quote(args.coll)}", token=tok)
    if st != 200:
        raise SystemExit(f"读回失败 ({st}): {raw.decode('utf-8', 'ignore')[:400]}")
    res = json.loads(raw.decode("utf-8"))
    docs = res.get("docs") or []

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for d in docs:
        doc_id = d["id"]
        if doc_id.startswith("__selftest_"):
            continue
        (out_dir / f"{doc_id}.json").write_text(json.dumps(d["data"], ensure_ascii=False, indent=2), encoding="utf-8")

    if args.jsonl:
        with Path(args.jsonl).open("w", encoding="utf-8") as f:
            for d in docs:
                if d["id"].startswith("__selftest_"):
                    continue
                f.write(json.dumps({"id": d["id"], "data": d["data"], "updatedAt": d.get("updated_at")}, ensure_ascii=False) + "\n")

    print(f"PULLED: coll={args.coll} docs={len(docs)} -> {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Open-Guji 原生审阅页发布与读回工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_pub = sub.add_parser("publish", help="上传 HTML、签发浏览器链接并做真库自测")
    p_pub.add_argument("html", help="本地 HTML 文件路径")
    p_pub.add_argument("--slug", required=True, help="页面 slug（ASCII 字母数字 _ -）")
    p_pub.add_argument("--coll", required=True, help="后台存档集合名（须与页内 D.coll 一致）")
    p_pub.add_argument("--ttl-days", type=float, default=30.0, help="链接有效天数（默认 30，最大 90）")
    p_pub.add_argument("--no-shim", action="store_true", help="不注入兼容垫片")
    p_pub.add_argument("--skip-selftest", action="store_true", help="跳过发前真库写/读/删自测（不建议）")

    p_pull = sub.add_parser("pull", help="读回该集合的全部用户点选文档")
    p_pull.add_argument("--coll", required=True, help="后台存档集合名")
    p_pull.add_argument("--out-dir", required=True, help="输出目录（每份文档一个 <id>.json，可直接喂 expand / check_cluster）")
    p_pull.add_argument("--jsonl", help="可选：另存一份类 db_list 格式 jsonl")

    p_test = sub.add_parser("test-signed", help="对已有签名链接做一次写/读/删自测")
    p_test.add_argument("--url", required=True)

    args = ap.parse_args()
    if args.cmd == "publish":
        cmd_publish(args)
    elif args.cmd == "pull":
        cmd_pull(args)
    elif args.cmd == "test-signed":
        self_test_signed(args.url)


if __name__ == "__main__":
    main()
