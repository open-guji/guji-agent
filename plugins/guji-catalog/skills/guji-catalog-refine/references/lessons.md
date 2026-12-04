# 教训与工程坑

都是实际发生过的；前五条出自先秦典籍道，后面出自收官专项和秦汉批 1。

## 方法

1. **把规矩写成会跑的检查。** 《師曠》那条班固注：凭记忆写进 period_basis，被自己的粗检抓出来删掉；三天后改写 description 时从旧 description 里抄了回来。文档里的教训一个字没起作用，直到写了十行脚本：description 里凡称「班固注」者，引文须能在本条 indexed_by 对上。每被咬一次加一项检查，不指望一次设计完。
2. **归一必须全表转换，不能手工列举。** 手工的「与→與、后→後」漏了「从」，报出一条假阳性。定式：NFKC → opencc s2t 全表 → 去标点（全角半角都要）。

   ```python
   import unicodedata, re
   from opencc import OpenCC
   _cc = OpenCC('s2t')
   PUNCT = re.compile(r'[，。、；：？！「」『』《》〈〉（）()\[\]{}<>,.;:?!\'"`~—－\-–…‧・\s·　]')
   def norm(s): return PUNCT.sub('', _cc.convert(unicodedata.normalize('NFKC', s or '')))
   ```

   一个归一做了一半的检查器会稳定地制造假阳性，比没有检查器更危险。
3. **先摸底再动手，先做样板再批量。** 先秦先跑一遍现状分布才知道分几批；用户在 6 条样板上定的四条（争议写两造、本库取舍要写、断代理由不写、佚文查不到明写）比事后返工便宜。
4. **拿「栏是空的」当「活没做」是同一个坑。** `period` 阙载、`loss_status` 空、description「过简」的惟一志著录条，都曾被误当缺陷。
5. **别把「要求」读成「已完成」。** 交接里写「由某道提规格」，后来被读成「某道已提」。

## 口径

6. **main 上没有，不等于没有。** 秦汉的两汉调查与方案早就存在，只是在未合并的分支上；开工前先查旧分支与 PR，再说「没建过账」。
7. **同一个数，换个仓、换个判据、换个时点就不同。** 秦汉 period=qin-han：09-14 为 2,535，12-04 为 6,876。
8. **检查器要跟着现行 schema 走。** 旧版 audit_classic 的「题名不符」「单向关系」两项在现行 schema（related_works 不写 title、反向词只在产物里）下全是假阳性；`collected_in` 的目标现可以是 Work。批量重跑前先对 schema 的最近改动。

## 工程

9. `git diff --name-only` 对非 ASCII 路径输出八进制转义，喂给 `json.loads` 会崩；崩了之后用 `;` 接的 `git add -A && git commit` 照跑，会把冲突标记提交上去。用 `-z` 或 `core.quotepath=false`；commit 前必跑 `grep -rl '^<<<<<<<'` 与全库 JSON 解析。
10. **年代数字凭记忆必错**（《太素》钞本仁和三年与仁安二年差 281 年）。所引年代当场核对。
11. 维基文库的《汉书》卷三十剥夹注，不能拿来验班固自注。
12. 多线并行时同一批文件上游也在动：推送前 `git fetch` 看 `merge-base..origin/main` 对这批文件的改动，**只在自己那一栏动手，其余取上游**；并行改同一 Work 的两个 PR 会 revision 冲突，从最新 main 重跑脚本再推。
13. 写域含 `contained_in` 的专项，写域应显式写明「必要时可新建所需的 Collection」，否则线要么越界、要么卡住只能写待办单。
14. 不要为凑数而全补：先秦 199 条的 description 花了两周，秦汉非 article 光无 description 的就 2,144 条，约 10 倍。分档，只做头部。
