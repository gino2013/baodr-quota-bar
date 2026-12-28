[English](README.md) | **繁體中文**

# herdr-quota-bar

![額度列](mods/quota-bar/preview.zh-TW.png)

在 [Herdr](https://herdr.dev) 底部隨時顯示 **Claude Code、Codex、Antigravity（反重力）** 的剩餘額度和重置時間。

## 安裝

把這段貼給你在 Herdr 裡的 agent（Claude Code、Codex 都可以）：

```
安裝這個 Herdr mod：https://github.com/gino2013/herdr-quota-bar（mods/quota-bar）。
先讀 RECIPE.md 和程式碼，如果我有用 Claude Code，幫我設定 statusline。
```

或手動安裝：

```sh
git clone https://github.com/gino2013/herdr-quota-bar
cp -R herdr-quota-bar/mods/quota-bar ~/.config/herdr-app/mods/
```

需要 `python3`；Claude 要多一行 statusline 設定（見 [RECIPE.md](mods/quota-bar/RECIPE.md)）。
沒裝的工具不會顯示。目前只在 macOS 測過。

## 使用

- 顏色看剩餘百分比：綠 ≥70%、黃 40–69%、橘 15–39%、紅 <15%。
- 點任一個工具，看用得太快還是很充裕、照這速度何時用完。
- ⚠ 代表這個週期撐不到重置就會用完。
- 右邊的 `中`／`EN` 按鈕切換語言。

想加小圖示：把 `Claude.png`、`Codex.png`、`Antigravity.png` 放進 `icons/`，並在區塊 props 加上 `"icons": true`。

換主題和背景：[herdr-themes](https://github.com/gino2013/herdr-themes)
