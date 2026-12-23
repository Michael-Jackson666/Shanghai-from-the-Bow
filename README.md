<h1 align="center">潮来灯起</h1>

<p align="center">船头看上海　·　<em>Shanghai from the Bow</em></p>

<!-- FILM_LINK -->

<p align="center">
  <a href="assets/00-bund.webp"><img src="assets/00-bund.webp" width="100%" alt="从游船前甲板望向外滩，栏杆斜指江海关钟楼，穹顶下的金色灯光映在江上"></a><br>
  <sub>00:55　·　外滩，江海关钟楼与穹顶　·　25 mm</sub>
</p>

**钟响的时候，钟楼在画外。**

我坐在船头，望着前面那艘小艇。它的航灯在江面上拖着一小截金线。三帧之后，低音落下，两岸的灯也落进了水里。

我用一支 25 毫米的镜头，把黄浦江的昼夜收进了一分钟。这一分钟，船走了两百四十米。

## 01　迎浪

<p align="center">
  <a href="assets/01-crossing.webp"><img src="assets/01-crossing.webp" width="49%" alt="晴天下的陆家嘴，橙色工作艇驶过三座高楼下方，近处露出一道弧形扶手"></a>
  <a href="assets/02-wake.webp"><img src="assets/02-wake.webp" width="49%" alt="目光转向航道，工作艇来到左侧，斜斜的白浪向木甲板前的栏杆靠近"></a><br>
  <sub>00:05　陆家嘴　　／　　00:12　船头的白浪</sub>
</p>

我跟着橙色的工作艇转过头。它已经开远了，留下的白浪才斜着赶到脚下。甲板轻轻抬了一下，又落回去。

## 02　钟响

<p align="center">
  <a href="assets/03-twilight.webp"><img src="assets/03-twilight.webp" width="49%" alt="粉紫暮色中，小艇在船头偏左，两岸楼群只剩深蓝色的轮廓"></a>
  <a href="assets/04-lights.webp"><img src="assets/04-lights.webp" width="49%" alt="同一段航道上，小艇仍在栏杆前方，左岸红色楼宇和右岸成排的金灯映入江中"></a><br>
  <sub>00:29.46　暮色　　／　　00:30.50　两岸亮灯</sub>
</p>

顺着栏杆中央偏左的那根立柱往上看，小艇还在。钟声的尾音还没散，水面上已经多了两排灯。

## 03　回望

<p align="center">
  <a href="assets/05-pudong.webp"><img src="assets/05-pudong.webp" width="49%" alt="浦东三塔亮起，上海中心的白色塔冠、金茂尖顶和东方明珠的红光倒映在江面"></a>
  <a href="assets/06-afterglow.webp"><img src="assets/06-afterglow.webp" width="49%" alt="回望浦西，钟楼移到画面右侧，外滩的金色倒影被近处的波纹打碎"></a><br>
  <sub>00:44　浦东三塔　　／　　00:59　浦西碎金</sub>
</p>

从浦东望回外滩，又见钟面。岸上的窗子排得整整齐齐，到了水里，一扇也拼不回去。

## 把相机安在船头

我用 Python 在 Blender 里搭起两岸，用 Cycles 渲染这部 CG 短片。相机离甲板 1.18 米，和栏杆一起随船起伏。第 29.875 秒，钟声先到。第 30 秒，七组灯沿着江岸从右向左亮起。

在仓库根目录用 Python 3 运行下面两条命令，先看七组灯依次亮起，再读船身过浪时的起伏和倾角。只需标准库。

```sh
python3 -B scripts/lights.py
python3 scripts/motion.py
```

[灯光时序](scripts/lights.py)　·　[航迹与波浪](scripts/motion.py)　·　[船头小样](scripts/study.py)

点击图片可放大。[制作笔记](docs/production.md)收录了七个机位，也写下了怎样用 Blender 重建迎浪的五秒。

---

**《潮来灯起 · 船头看上海》**　钟响亮灯版<br>
60 秒 · 1920 × 1080 · 24 fps · [素材授权](THIRD_PARTY.md)

配乐与钟声由 Sound 生成，江风、浪声和引擎声由程序合成。日间天空来自 [Poly Haven](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)。

地图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL](https://opendatacommons.org/licenses/odbl/1-0/)<br>
瓦片 © [OpenMapTiles](https://openmaptiles.org/) · [OpenFreeMap](https://openfreemap.org/)
