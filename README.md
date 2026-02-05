# Minimal 3D FPS Prototype (Pygame + PyOpenGL)

这是一个**可直接运行的基础 3D FPS 原型**，使用 **Python 3.10+**、**Pygame** 负责窗口/输入/主循环，使用 **PyOpenGL** 完成 3D 渲染。支持第一人称视角、WASD 移动、鼠标射击以及基于射线投射的命中判定。

## 功能概览

- **第一人称视角**：鼠标控制视角（Yaw/Pitch），Pitch 限制在 -89°~+89°。
- **移动**：`WASD` 平面移动（XZ），`Shift` 冲刺。
- **射击**：鼠标左键发射射线（raycast），附带短暂弹道光效。
- **目标立方体**：
  - **蓝色**：命中 +1 分，命中后闪烁/缩放反馈并重生。
  - **黑色**：命中 -1 分，命中后红色 HUD 闪烁 + 屏幕轻微抖动并重生。
  - **金色**：命中 +2 分，命中后闪烁/缩放反馈并重生。
- **HUD**：中央十字准星与得分显示。

> 说明：本示例未实现跳跃。若需要跳跃，可在 `FPSGame._update` 中加入垂直速度/重力并响应 `Space`。

## 运行方式

### 依赖

- Python 3.10+
- pygame
- PyOpenGL

安装依赖：

```bash
pip install pygame PyOpenGL
```

### 启动

```bash
python main.py
```

## 操作说明

- 鼠标移动：控制视角（Yaw/Pitch）
- 鼠标左键：射击
- `WASD`：移动
- `Shift`：冲刺
- `Esc`：退出

## 代码结构

- `main.py`：全部逻辑（主循环、输入、渲染、射线检测、目标重生、HUD）

## 备注

- 使用 OpenGL 立即模式绘制（便于示例最小化）。
- 使用 `ray_aabb_intersection` 做射线与 AABB 立方体检测。

祝你玩得开心！
