# 蛋白质设计统一 CLI 参数手册

本文档只介绍当前 `protein_design.py` **已经支持** 的 CLI 参数。  
原则如下：

- 文档里写到的参数，`protein_design.py` 里必须真实支持
- 没有显式开关的底层参数，统一通过 `--set` 或 `--*-extra` 覆盖
- 所有运行都建议走统一入口，不直接调用零散脚本

统一入口：

```bash
python protein_design.py ...
```

默认 target：

```bash
example/target/5C3T_18-132.pdb
```

支持工具：

- `bindcraft`
- `boltzgen`
- `rfdiffusion`
- `pxdesign`

一键后台运行 4 个工具：

```bash
python scripts/run_all_background.py --target 5C3T_18-132 --trajectories 1 --gpus 0,1,2,3
python scripts/status_background.py
```

停止后台任务：

```bash
python scripts/stop_background.py
```

检查本地安装是否完整：

```bash
python scripts/validate_setup.py
```

## 一、通用参数

这些参数对 4 个工具统一生效。

### `--list-targets`

列出内置 target preset，并直接退出。

示例：

```bash
python protein_design.py --list-targets
```

### `--tool`

选择工具。

可选值：

- `bindcraft`
- `boltzgen`
- `rfdiffusion`
- `pxdesign`

示例：

```bash
python protein_design.py --tool rfdiffusion ...
```

### `--target`

选择内置 target preset 名称。  
当前已内置：

- `5C3T_18-132`
- `8TCG`

示例：

```bash
python protein_design.py --tool bindcraft --target 5C3T_18-132 ...
```

### `--target-file`

覆盖 preset 中默认 target 文件。  
支持相对路径或绝对路径。建议优先用相对路径。

示例：

```bash
python protein_design.py \
  --tool pxdesign \
  --target custom \
  --target-file example/target/5C3T_18-132.pdb ...
```

### `--target-chains`

指定 target 中保留哪些链。  
格式：逗号分隔。

示例：

```bash
--target-chains A,B,C
```

说明：

- 使用自定义 `--target-file` 时，`bindcraft` / `boltzgen` / `pxdesign` 建议同时给 `--target-chains`
- `rfdiffusion` 也支持，会影响 target selection

### `--hotspots`

指定热点残基。  
格式：逗号分隔，如：

```bash
--hotspots A150,B150
```

作用：

- `bindcraft` -> `target_hotspot_residues`
- `boltzgen` -> `binding_types`
- `rfdiffusion` -> `select_hotspots`
- `pxdesign` -> `target.chains.<chain>.hotspots`

### `--length`

设计长度。支持：

- 单值：`60`
- 范围：`50-70`

不同工具的映射：

- `bindcraft` -> `lengths`
- `boltzgen` -> `protein.sequence`
- `rfdiffusion` -> binder segment length
- `pxdesign` -> `binder_length`

### `--trajectories`

设计数量 / 候选数量。

默认值：

- `4`

说明：

- 这是当前统一 CLI 的默认测试强度
- 该默认值偏向 32G 级显存 / 5090 可运行

### `--gpu`

指定运行 GPU 编号。

示例：

```bash
--gpu 2
```

### `--output-dir`

指定本次运行输出目录。  
未指定时，默认写入：

```bash
example/output/<tool>/run_时间戳
```

### `--set`

通用配置字段覆盖。  
格式：

```bash
--set path=value
```

可以重复传多次。

示例：

```bash
python protein_design.py \
  --tool pxdesign \
  --set binder_length=72 \
  --set target.chains.C=all \
  --dry-run
```

说明：

- 适用于模板 JSON / YAML 字段
- 这是“所有可配置字段都能从 CLI 改”的主补充机制之一

### `--nohup`

后台运行。  
统一 CLI 会自动把 stdout/stderr 重定向到：

```bash
example/output/<tool>/cli_时间戳.log
```

### `--dry-run`

只打印最终生成的配置和命令，不实际执行。

这是最推荐的调试方式。

## 二、BindCraft 参数

BindCraft 相关 CLI 参数如下。

### `--bindcraft-advanced`

指定 BindCraft 的 advanced JSON。

默认值：

```bash
example/8tcg_advanced_optimized.json
```

### `--bindcraft-filters`

指定 BindCraft 的 filters JSON。

默认值：

```bash
tools/BindCraft/settings_filters/default_filters.json
```

### `--bindcraft-extra`

把原始 CLI 参数直接追加到底层 `bindcraft.py` 命令。  
可重复传多次。

示例：

```bash
python protein_design.py \
  --tool bindcraft \
  --bindcraft-extra "--some-flag value" \
  --dry-run
```

### BindCraft 参数映射说明

统一 CLI 中的这些通用参数会映射到 BindCraft 配置：

- `--target` -> `binder_name`
- `--target-file` -> `starting_pdb`
- `--target-chains` -> `chains`
- `--hotspots` -> `target_hotspot_residues`
- `--length` -> `lengths`
- `--trajectories` -> `number_of_final_designs`
- `--output-dir` -> `design_path`

### BindCraft 示例

```bash
python protein_design.py \
  --tool bindcraft \
  --target 5C3T_18-132 \
  --target-file example/target/5C3T_18-132.pdb \
  --target-chains A \
  --hotspots A75 \
  --length 40 \
  --trajectories 4 \
  --gpu 0
```

## 三、BoltzGen 参数

### `--boltz-protocol`

指定 BoltzGen protocol。

可选值：

- `protein-anything`
- `peptide-anything`
- `protein-small_molecule`
- `nanobody-anything`
- `antibody-anything`
- `protein-redesign`

默认值：

- `protein-anything`

### `--boltz-diffusion-batch-size`

指定 BoltzGen diffusion batch size。

如果不显式传，统一 CLI 默认会自动取：

```text
min(--trajectories, 2)
```

这是为了兼顾 GPU 利用率和 32G 级显存安全。

### `--boltz-inverse-fold-num-sequences`

指定 inverse folding 每个 backbone 生成多少条序列。

### `--boltz-steps`

限制 BoltzGen 只跑指定步骤。  
支持多个值：

- `design`
- `inverse_folding`
- `design_folding`
- `folding`
- `affinity`
- `analysis`
- `filtering`

示例：

```bash
--boltz-steps design inverse_folding folding
```

### `--boltz-reuse`

开启 `--reuse` 模式。

### `--boltz-extra`

把原始参数直接追加到底层 `boltzgen run` 命令。  
可重复传多次。

示例：

```bash
python protein_design.py \
  --tool boltzgen \
  --boltz-extra "--alpha 0.005" \
  --dry-run
```

### BoltzGen 参数映射说明

统一 CLI 中这些参数会映射到 BoltzGen design spec：

- `--target-file` -> `entities[0].file.path`
- `--target-chains` -> `entities[0].file.include`
- `--hotspots` -> `entities[0].file.binding_types`
- `--length` -> 最后一个 `protein` 实体的 `sequence`
- `--trajectories` -> `--num_designs`

### BoltzGen 示例

```bash
python protein_design.py \
  --tool boltzgen \
  --target 5C3T_18-132 \
  --target-file example/target/5C3T_18-132.pdb \
  --target-chains A \
  --hotspots A75 \
  --length 40 \
  --trajectories 4 \
  --gpu 1 \
  --boltz-diffusion-batch-size 2
```

## 四、RFdiffusion 参数

### `--rfd-batch-size`

指定 RFdiffusion3 单批 diffusion batch size 上限。

默认值：

- `2`

说明：

- 统一 CLI 会自动计算：
  - `diffusion_batch_size = min(trajectories, rfd_batch_size)`
  - `n_batches = ceil(trajectories / diffusion_batch_size)`

### `--rfd-extra`

把原始 `key=value` 形式参数直接追加到底层 `rfd3` 命令。  
可重复传多次。

### `--mpnn-num-seqs`

RFdiffusion 结束后，MPNN 每个 backbone 采样多少条序列。

默认值：

- `1`

### `--mpnn-temperature`

RFdiffusion 后处理 MPNN 的采样温度。

默认值：

- `0.1`

### `--mpnn-extra`

把原始参数直接追加到 `scripts/rfdiffusion_mpnn.py`。  
可重复传多次。

### RFdiffusion 参数映射说明

统一 CLI 当前使用 RFD3 release dialect：

- `dialect = 2`
- binder contig 自动拼成：
  - `<length>,/0,<target selection>`

其中：

- `--target-file` -> `input`
- `--target-chains` -> target selection
- `--hotspots` -> `select_hotspots`
- `--length` -> binder segment

RFdiffusion 完成后，会自动调用：

- `scripts/rfdiffusion_mpnn.py`

### RFdiffusion 示例

```bash
python protein_design.py \
  --tool rfdiffusion \
  --target 5C3T_18-132 \
  --target-file example/target/5C3T_18-132.pdb \
  --target-chains A \
  --hotspots A75 \
  --length 40 \
  --trajectories 4 \
  --gpu 2 \
  --rfd-batch-size 2 \
  --mpnn-num-seqs 2
```

## 五、PXDesign 参数

### `--px-preset`

指定 PXDesign pipeline preset。

默认值：

- `extended`

### `--px-dtype`

指定 PXDesign 推理 dtype。

可选值：

- `fp32`
- `bf16`

默认值：

- `bf16`

### `--px-n-step`

指定 PXDesign diffusion steps。

默认值：

- `400`

### `--px-n-max-runs`

指定 PXDesign 最大设计轮数。

默认值：

- `1`

### `--px-extra`

把原始参数直接追加到底层 `pxdesign pipeline` 命令。  
可重复传多次。

示例：

```bash
python protein_design.py \
  --tool pxdesign \
  --px-extra "--eta_max 2.0" \
  --dry-run
```

### PXDesign 参数映射说明

统一 CLI 会把这些参数写入 PXDesign 输入 YAML：

- `--target-file` -> `target.file`
- `--target-chains` -> `target.chains`
- `--hotspots` -> `target.chains.<chain>.hotspots`
- `--length` -> `binder_length`

### PXDesign 示例

```bash
python protein_design.py \
  --tool pxdesign \
  --target 5C3T_18-132 \
  --target-file example/target/5C3T_18-132.pdb \
  --target-chains A \
  --hotspots A75 \
  --length 40 \
  --trajectories 4 \
  --gpu 3 \
  --px-preset extended \
  --px-dtype bf16
```

## 六、如何覆盖“所有其它底层参数”

如果统一 CLI 没有把某个底层参数做成显式开关，你有两条标准路径：

### 方式 A：`--set`

用于覆盖模板文件里的任意 JSON / YAML 字段。

示例：

```bash
python protein_design.py \
  --tool pxdesign \
  --set binder_length=72 \
  --set target.chains.A.hotspots='[75,76]' \
  --dry-run
```

### 方式 B：`--*-extra`

用于把参数原样透传到底层工具 CLI。

可用的透传开关：

- `--bindcraft-extra`
- `--boltz-extra`
- `--rfd-extra`
- `--mpnn-extra`
- `--px-extra`

这就是当前“所有可由 CLI 传入的底层参数也可从统一 CLI 传入”的实现方式。

## 七、内置 target preset

### `8TCG`

- BindCraft: `example/target/8TCG_pruned.pdb`
- BoltzGen: `example/target/8TCG_pruned.cif`
- RFdiffusion: `example/target/8TCG.pdb`
- PXDesign: `example/target/8TCG_pruned.cif`
- 默认链：`A,B,C`
- 默认热点：`A150,B150`

### `5C3T_18-132`

- 默认 target 文件：`example/target/5C3T_18-132.pdb`
- 默认链：`A`
- 默认热点：无

推荐用它做轻量回归：

```bash
python protein_design.py --tool rfdiffusion --target 5C3T_18-132 --length 40 --trajectories 1 --gpu 0
python protein_design.py --tool bindcraft --target 5C3T_18-132 --length 40 --trajectories 1 --gpu 0 --dry-run
python protein_design.py --tool boltzgen --target 5C3T_18-132 --length 40 --trajectories 1 --gpu 0 --dry-run
python protein_design.py --tool pxdesign --target 5C3T_18-132 --length 40 --trajectories 1 --gpu 0 --dry-run
```

## 八、推荐排错方式

先看配置，再看命令：

```bash
python protein_design.py --tool rfdiffusion --target 5C3T_18-132 --dry-run
```

再检查输出目录：

```bash
find example/output -maxdepth 3 -type d | tail
```

## 九、项目结构文档

更完整的项目结构和运行说明见：

- [docs/PROJECT_LAYOUT.md](../docs/PROJECT_LAYOUT.md)
- [docs/PXDESIGN_GPU.md](../docs/PXDESIGN_GPU.md)
