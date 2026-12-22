"""crop_cell：右上原点页坐标要镜像再裁；自检能抓到没镜像（CV4 2026-12-22）。需要 Pillow，没装就跳过。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "guji" / "scripts"))
try:
    from PIL import Image, ImageDraw
    import crop_cell as C
except ImportError:  # pragma: no cover
    C = None


@unittest.skipIf(C is None, "没装 Pillow")
class CropCellTest(unittest.TestCase):
    def _page(self):
        img = Image.new("L", (200, 100), 255)
        d = ImageDraw.Draw(img)
        d.rectangle((20, 10, 40, 30), fill=0)      # 左上原点：左侧一块墨
        d.rectangle((60, 40, 80, 60), fill=0)
        return img

    def test_mirror_conversion(self):
        # 左上原点 (20,10,40,30) 对应右上原点 x0=W-1-40=159, x1=W-1-20=179
        self.assertEqual(C.page_box_to_image_box([159, 10, 179, 30], 200), (20, 10, 40, 30))

    def test_orientation_check_passes_when_mirrored_and_fails_when_not(self):
        img = self._page()
        right = [[159, 10, 179, 30], [119, 40, 139, 60]]
        self.assertGreater(C.orientation_check(img, right, sample=2), 1.05)
        with self.assertRaises(AssertionError):
            C.orientation_check(img, [[20, 10, 40, 30], [60, 40, 80, 60]], sample=2)   # 把左上原点坐标当右上原点喂

    def test_crop_has_ink_in_mark(self):
        img = self._page()
        c = C.crop_cell(img, [159, 10, 179, 30], mark=False)
        self.assertLess(min(c.convert("L").tobytes()), 10)


if __name__ == "__main__":
    unittest.main()
