# 哥特圣殿大厅 / Gothic Sanctuary Hall

这是一座**程序化建模**的哥特圣殿大厅（procedural Gothic sanctuary hall），不是摄影测量模型。

当前文件是 **v6**：已去掉电影感体积光 / 神光（god ray），并在室内墙与外观壳体上加了窗户。细节见 [`preview/v6-iter/notes.md`](preview/v6-iter/notes.md)。

## 文件

| 文件 | 说明 |
|------|------|
| `gothic-cathedral-hall.blend` | **Blender 4.3** 源文件，原始场景 |
| `gothic-cathedral-hall.glb` | 从源文件导出的完整原始模型。体积约 108 MB，由 **Git LFS** 存储 |
| `gothic-cathedral-hall-compressed.glb` | **Draco** 网格压缩 + **WebP** 纹理的轻量版本，便于查看；同样经 Git LFS 跟踪 |
| `preview/` | 主视角、备用视角、天花、外观与墙面细节预览 |
| `assets/LICENSES.md` | 贴图与引用模型的许可说明 |
| `scripts/` | `build_v5.py`、`refine_v5.py`，以及 v6 的 `build_v6.py`、`refine_v6.py`、`fix_v6_interior_windows.py` |

## 如何打开

- 用 **Blender 4.3** 打开 `gothic-cathedral-hall.blend`。
- 完整 `.glb` 与压缩版 `.glb` 都可以在 Blender 中导入。压缩版使用 Draco，请用 Blender 或其它支持 Draco 的查看器打开。

## 许可

所用贴图与部分道具来自 [Poly Haven](https://polyhaven.com/)，均为 **CC0**。清单见 [`assets/LICENSES.md`](assets/LICENSES.md)。

## Git LFS

仓库根目录的 `.gitattributes` 将 `gothic-cathedral-hall/*.glb` 交给 Git LFS。克隆后请安装 [Git LFS](https://git-lfs.com/) 并执行 `git lfs pull`，否则拿到的是指针文件，不是模型本体。
