# 取景与声音来源

[回到船头](README.md)　·　[制作笔记](docs/production.md)

## 两岸

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)<br>
矢量瓦片由 [OpenFreeMap](https://openfreemap.org/) 提供，采用 © [OpenMapTiles](https://openmaptiles.org/) 数据结构。

江岸的曲线和街区的建筑轮廓来自地图。建模时拉直了部分码头，估算了部分楼高，另用程序搭建地标。照片只用来核对取景和建筑比例，未用作背景或贴图。七幅静帧共用上述[地图署名](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)。

<details>
<summary>地图数据的转换方法 · ODbL 1.0 第 4.6 条</summary>

地图中间数据沿用 ODbL 1.0。这里提供生成方法，不附瓦片。数据源为 OpenFreeMap 的 `20261220_080001_pt` 版，层级 14，按横坐标 13720 至 13723、再按纵坐标 6693 至 6695 的升序读取 12 块瓦片。

下列函数接收已解码的矢量瓦片记录，保留图层、要素和路径的原始顺序。每条路径从一个 MoveTo 开始，使用左上原点的瓦片整数坐标，遇到 ClosePath 不追加首点。`tags` 保留全部属性，`extent` 为图层的坐标范围。输出是按图层分组的属性与局部米制坐标。

```python
import math

def convert(records):
    scale = 40075016.686 * math.cos(math.radians(31.2336)) / 16384
    layers = {"building", "transportation", "water", "landcover", "landuse", "park"}
    result, seen = {}, set()
    for x, y, layer, tags, path, extent in records:
        if layer not in layers:
            continue
        points = [(round((x + u / extent - 13721.85031111111) * scale, 2),
                   round((6694.393106647262 - y - v / extent) * scale, 2))
                  for u, v in path]
        edges = zip(points, points[1:] + points[:1])
        area = sum(a * d - b * c for (a, b), (c, d) in edges) / 2
        if layer == "building" and area >= -65:
            continue
        center = tuple(round(sum(axis) / len(points), 1) for axis in zip(*points))
        key = layer, center, round(area)
        if key not in seen:
            result.setdefault(layer, []).append([tags, points])
            seen.add(key)
    return result
```

用这一版瓦片核对，转换结果包含 11,396 条建筑轮廓和 151 条水体路径。楼高估算与岸线调整在建模阶段完成，未回写地图数据。

</details>

## 天空

白天的云层、环境光和水面反射用到了 Poly Haven 的 [Kloofendal 48d Partly Cloudy (Pure Sky)](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)，适用 [CC0](https://polyhaven.com/license)。入夜后，渐变与程序云层取代了日间天空。仓库不含 HDRI 原文件。

## 声音

发动机、江风、碎浪和气泡声由程序合成。器乐配乐《潮来灯起》和独立的钟楼音效由 AI 音频工具 Sound 为本片生成。钟声经过调音和延迟处理，模拟从对岸传来的回声。片中没有采入网络视频的声音。

这里仅记录声音的制作方式。仓库不分发影片、音轨或采样，也未授予音频再分发许可。上述地图与天空的许可各自适用于相应素材，文字、静帧和项目代码未另行授予开放许可。
