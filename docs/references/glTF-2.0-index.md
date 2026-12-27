# glTF 2.0 规范资料索引

> 索引对象：[glTF-2.0.pdf](./glTF-2.0.pdf)（本目录）
> 编制日期：2026-12-26。页码均为 PDF 实际页码，可直接跳转。

## 一、文件基本信息

| 项目 | 内容 |
|---|---|
| 文档标题 | glTF™ 2.0 Specification（glTF 2.0 规范） |
| 作者/维护方 | The Khronos® 3D Formats Working Group（Khronos 3D 格式工作组） |
| 版权 | Copyright 2013–2021 The Khronos Group Inc.（p.11 前言：未修改副本可自由使用，实现与商标使用需按 Khronos IP 政策成为 Adopter） |
| 生成工具 | Asciidoctor PDF 1.6.0（基于 Prawn） |
| 文档日期 | 2021-10-11 |
| 总页数 | 199 页 |
| 格式 | PDF 1.4，含完整书签大纲 |

## 二、文档概览

glTF（GL Transmission Format）是 Khronos 制定的 **API 无关的运行时 3D 资产传输格式**，用于在 3D 内容创作工具与现代图形应用之间高效、可扩展、可互操作地传递 3D 内容（p.12）。

一个 glTF 资产由三部分组成（p.18）：
- **`.gltf`**：JSON 文件，包含完整场景描述（节点层级、材质、相机、网格/动画等描述信息）；
- **`.bin`**：二进制文件，包含几何、动画等基于缓冲的数据；
- **图像文件**（`.jpg` / `.png`）：纹理图像。

二进制与图像也可通过 Data URI 内嵌于 JSON，或以 **GLB** 单文件容器形式存放。glTF 2.0 明确**不是**流式格式、**不是**创作（authoring）格式、也不以人类可读为目标（p.18）。

## 三、章节索引（按 PDF 书签）

### Chapter 1. Foreword（前言，p.11）
版权与 Khronos 知识产权政策说明。

### Chapter 2. Introduction（导论，p.12–22）
| 小节 | 页码 | 内容摘要 |
|---|---|---|
| 2.1 General | p.12 | glTF 定位：API 无关的运行时资产交付格式 |
| 2.2 Document Conventions | p.12 | 规范术语（MUST/SHOULD/MAY 等）、说明性语言约定 |
| 2.2.4 Normative References | p.15 | 规范性引用：外部规范与媒体类型注册（2.2.4.2，p.16） |
| 2.3 Motivation and Design Goals | p.17 | 设计动机与目标（说明性章节） |
| 2.4 glTF Basics | p.18 | glTF 资产三要素：.gltf / .bin / 图像文件；GLB 容器 |
| 2.5 Versioning | p.18 | 版本化规则：次版本更新的兼容性约束 |
| 2.6 File Extensions and Media Types | p.18 | 文件扩展名与媒体类型（.bin/.glbin/.glbuf；PNG/JPEG 约束） |
| 2.7 JSON Encoding | p.19 | JSON 编码要求：UTF-8 无 BOM、数字格式、互操作性注意事项 |
| 2.8 URIs | p.21 | URI 引用规则：相对/绝对路径、Data URI、外部资源解析 |

### Chapter 3. Concepts（核心概念，p.23–72）★ 重点章节
| 小节 | 页码 | 内容摘要 |
|---|---|---|
| 3.2 Asset | p.23 | asset 对象：版本声明、copyright、generator |
| 3.3 Indices and Names | p.24 | 对象索引与命名约定 |
| 3.4 Coordinate System and Units | p.25 | **右手坐标系、+Y 向上、米为单位** |
| 3.5 Scenes | p.25 | 场景、节点层级、TRS 变换（3.5.3，p.27） |
| 3.6.1 Buffers and Buffer Views | p.29 | 缓冲区与缓冲视图；GLB 内嵌缓冲（3.6.1.2，p.31） |
| 3.6.2 Accessors | p.32 | 访问器：数据类型（3.6.2.2，p.33）、稀疏访问器（3.6.2.3，p.34）、对齐（3.6.2.4，p.35）、边界 min/max（3.6.2.5，p.38） |
| 3.7.2 Meshes | p.38 | 网格与图元；形态目标 Morph Targets（3.7.2.2，p.42） |
| 3.7.3 Skins | p.45 | 蒙皮：关节层级（3.7.3.2，p.46）、蒙皮属性 JOINTS_*_WEIGHTS（3.7.3.3，p.47） |
| 3.7.4 Instantiation | p.49 | 实例化：节点复用与 mesh 引用 |
| 3.8 Texture Data | p.51 | 纹理：textures/images/samplers 三层结构；滤波与寻址（3.8.4，p.54）；非 2 的幂纹理（3.8.4.5，p.56） |
| 3.9 Materials | p.56 | 材质：**金属-粗糙度 PBR**（3.9.2，p.57）、附加纹理（法线/遮蔽/自发光，3.9.3，p.59）、Alpha 覆盖（3.9.4，p.61）、双面（3.9.5，p.62）、默认材质（3.9.6，p.62）、点线材质（3.9.7，p.62） |
| 3.10 Cameras | p.63 | 相机：视图矩阵（3.10.2，p.63）、透视/正交投影（3.10.3，p.63–65） |
| 3.11 Animations | p.65 | 动画：通道、采样器、插值模式（STEP/LINEAR/CUBICSPLINE） |
| 3.12 Specifying Extensions | p.71 | 扩展规范写法：extensionsUsed / extensionsRequired / 对象级 extensions |

### Chapter 4. GLB File Format Specification（GLB 二进制容器格式，p.73–75）
| 小节 | 页码 | 内容摘要 |
|---|---|---|
| 4.2–4.3 | p.73 | GLB 结构、`.glb` 扩展名与 `model/gltf-binary` 媒体类型 |
| 4.4.2 Header | p.74 | 12 字节头：magic `glTF`、version 2、总长度 |
| 4.4.3 Chunks | p.74 | JSON chunk（`JSON`，p.75）与 BIN chunk（`BIN\0`，p.75）布局与对齐规则 |

### Chapter 5. Properties Reference（属性参考，p.76–133）★ 速查手册
按对象列出**全部属性**及页码，写代码/校验时按此定位：

| 对象（节号） | 页码 | 主要属性 |
|---|---|---|
| 5.1 Accessor | p.76 | bufferView, byteOffset, componentType, normalized, count, type, min, max, sparse, name |
| 5.2–5.4 Accessor Sparse 及 indices/values | p.80 | 稀疏访问器存储 |
| 5.5–5.8 Animation / Channel / Target / Sampler | p.84 | channels, samplers, target.path, interpolation, input, output |
| 5.9 Asset | p.91 | version（必填）, minVersion, generator, copyright |
| 5.10 Buffer | p.93 | uri, byteLength |
| 5.11 Buffer View | p.94 | buffer, byteOffset, byteLength, byteStride, target |
| 5.12–5.14 Camera 及 orthographic/perspective | p.97 | type；xmag/ymag/zfar/znear；aspectRatio/yfov/zfar/znear |
| 5.15–5.16 Extension / Extras | p.102 | 扩展与自定义数据约定 |
| 5.17 glTF（根对象） | p.103 | extensionsUsed, extensionsRequired, 各资源数组, scene |
| 5.18 Image | p.107 | uri, mimeType, bufferView |
| 5.19–5.22 Material 及纹理信息/PBR | p.109 | pbrMetallicRoughness, normalTexture, occlusionTexture, emissiveTexture, emissiveFactor, alphaMode, alphaCutoff, doubleSided |
| 5.23–5.24 Mesh / Mesh Primitive | p.118 | primitives, attributes, indices, material, mode, targets, weights |
| 5.25 Node | p.121 | camera, children, skin, matrix, mesh, rotation, scale, translation, weights |
| 5.26 Sampler | p.125 | magFilter, minFilter, wrapS, wrapT |
| 5.27 Scene | p.127 | nodes |
| 5.28 Skin | p.128 | inverseBindMatrices, skeleton, joints |
| 5.29–5.30 Texture / Texture Info | p.130 | sampler, source；index, texCoord |

### Chapter 6. Acknowledgments（致谢，p.134–135）
编者、Khronos 工作组与特别感谢名单（说明性章节）。

### Appendix A. JSON Schema Reference（JSON Schema 参考，p.136–188）
33 个对象的完整 JSON Schema（A.1–A.33），可用于机器校验 .gltf 文件；与第 5 章对象一一对应。

### Appendix B. BRDF Implementation（BRDF 实现，p.189–197）
金属-粗糙度材质的渲染数学基础：金属/电介质结构（B.2.1–B.2.2）、微表面模型（B.2.3）、完整模型（B.2.4）、示例实现（B.3，p.193：Specular/Diffuse BRDF、Fresnel）与讨论（B.3.6，p.195），附参考文献（B.4，p.197）。

### Appendix C. Animation Sampler Interpolation Modes（动画插值模式，p.198–199）
STEP（C.2）、LINEAR（C.3）、SLERP 球面线性插值（C.4）、CUBICSPLINE 三次样条（C.5）的数学定义。

## 四、常用主题快速定位表

| 想找什么 | 去处 |
|---|---|
| 写一个最小可用 .gltf | §2.4（p.18）+ §5.17 glTF 根对象（p.103） |
| 手工拼 GLB 二进制 | Chapter 4（p.73–75） |
| 顶点数据怎么存（属性/索引/对齐） | §3.6（p.29–38）+ §5.24 Mesh Primitive（p.119） |
| 做骨骼动画/蒙皮 | §3.7.3（p.45–50）+ §3.11（p.65）+ §5.28 Skin（p.128） |
| PBR 材质参数 | §3.9.2（p.57）+ §5.22（p.115）；渲染原理见附录 B（p.189） |
| 透明/Alpha 处理 | §3.9.4（p.61）+ material.alphaMode/alphaCutoff（p.111–112） |
| 纹理采样与寻址 | §3.8.4（p.54）+ §5.26 Sampler（p.125） |
| 相机与投影 | §3.10（p.63）+ §5.12–5.14（p.97–102） |
| 坐标系与单位 | §3.4（p.25） |
| 机器校验 glTF | 附录 A JSON Schema（p.136） |
| 扩展开发 | §3.12（p.71）+ §5.15（p.102） |

## 五、备注

- 本规范**不含**任何已注册扩展的正文定义（如 KHR_materials_*、EXT_texture_*），扩展定义见 Khronos 官方 glTF registry 仓库，需要时可另行收集到本目录。
- 规范正文为英文；本索引的中文摘要仅供快速导航，精确语义以原文页码为准。