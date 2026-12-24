# Astra · 你的天象观测指南

[打开 Astra](https://xingli-night-sky.valiantsnow9.chatgpt.site/) · [下载工程压缩包](https://github.com/kingsleywang18-ops/astra-sky-guide/raw/refs/heads/main/astra-sky-guide.zip)

Astra 将交互式全天星图与 1926—2027 年的天象日历放在同一个静态网站里。可以从今天的天空开始，也可以直接翻到一百年前。

## 探索星空

- **今日夜空**　拖动时间轴，查看傍晚 18:00 至次日 06:00 的天空。星图中央是天顶，外圈是地平线。打开星名和星座连线，可对照方位、仰角查找天体。
- **历史日历**　1926—2025 年可按年月查询节气、月相、日月食、代表性彗星和流星雨。试试 [1986 年哈雷彗星回归](https://xingli-night-sky.valiantsnow9.chatgpt.site/#1986-02-09-哈雷彗星)。
- **观测指南**　2026—2027 年的卡片列出估算的可观测纬度带、观测时段、天气条件与器材。试试 [2026 年土星冲日](https://xingli-night-sky.valiantsnow9.chatgpt.site/#2026-10-04-土星冲日)。

## 本地运行

下载并解压 `astra-sky-guide.zip`，进入含有 `dist` 的目录。在已安装 Python 3 的电脑上运行以下命令。

```sh
python -m http.server 8000 --directory dist --bind 127.0.0.1
```

在浏览器中打开 <http://127.0.0.1:8000/>。部署到静态网站时，将 `dist` 设为网站根目录，保留内部相对路径，并启用 HTTPS 以支持浏览器定位。

## 工程结构

| 路径 | 内容 |
| --- | --- |
| `dist/index.html` | HTML、CSS、JavaScript、天象记录、时间换算和 Canvas 星图绘制 |
| `dist/catalog.js` | 恒星、星座连线等星图数据 |
| `dist/photos/` | 首页星空、银河底图及部分天象照片 |

浏览器获得授权后，在本机用经纬度确定时区，计算天体位置和观测窗口。拒绝或无法定位时采用香港参考位置。日历按香港日期编排，历史记录在各时区一致。部分实拍照片需要联网加载。星图模拟天体的几何位置，实际能见度还受天气、地形和光污染影响。

## 天文资料与署名

- 历法与星历参考 [香港天文台](https://www.hko.gov.hk/tc/gts/time/conversion.htm)、[日本国立天文台](https://eco.mtk.nao.ac.jp/koyomi/cande/index.html.en)及[美国海军天文台](https://aa.usno.navy.mil/data/MoonPhases)。
- 历史食象和彗星补充资料来自 [NASA 食典](https://eclipse.gsfc.nasa.gov/)、[JPL 大彗星目录](https://ssd.jpl.nasa.gov/sb/great_comets.html)和[格林尼治皇家博物馆](https://www.rmg.co.uk/collections/objects/rmgc-object-259670)等。具体条目附有来源。
- 位置计算使用 [Astronomy Engine](https://github.com/cosinekitty/astronomy)，星图数据取自 [D3-Celestial](https://github.com/ofrohn/d3-celestial)，时区查询使用 [tz-lookup](https://github.com/photostructure/tz-lookup)。
- 银河底图由 [ESO / S. Brunier](https://www.eso.org/public/images/eso0932a/) 的全天照片投影、选景和调色，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。首页背景署名为 ESO / Y. Beletsky、ESO / P. Horalek 和 ESO / S. Guisard。

项目原创代码使用 [Apache License 2.0](https://github.com/kingsleywang18-ops/astra-sky-guide/blob/main/LICENSE)。第三方库、字体、星表、照片及资料各自保留原作者的版权与许可。使用或再分发时请查阅各来源的条款及站内署名。
