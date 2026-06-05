# psd2csd EXE 打包说明

如果嵌入式 `dll` 方案在宿主程序里加载太麻烦，可以直接打包成单独的 `exe`。

这个仓库已经补了 PyInstaller 打包脚本：

- `tools/build_exe.py`

## 产物形态

- x86 单文件：`dist/exe/x86/psd2csd.x86.exe`
- x64 单文件：`dist/exe/x64/psd2csd.x64.exe`

默认构建的是单文件 `exe`。

如果你想改成目录模式，可以加 `--onedir`。

## 安装打包依赖

```powershell
py -3.14 -m pip install -e .[exe]
```

主线依赖现在按 `psd-tools>=1.10.9` 维护。

如果你要编 32 位：

```powershell
py -3.14-32 -m pip install -e .[exe]
```

## x86 特别说明

如果你在 32 位 Python 上执行 `pip install -e .[exe]`，很可能会因为 `psd-tools>=1.10.0` 这条依赖链把 `scipy` 拉进来，然后在 `Python 3.14 x86` 上源码编译失败。

这种情况下，不要继续用 `-e .[exe]`。

改用下面这套方式：

```powershell
py -3.14-32 -m pip install --upgrade pip setuptools wheel
py -3.14-32 -m pip install -r packaging\requirements-exe-x86.txt
py -3.14-32 -m pip install --no-deps psd-tools==1.8.37
```

说明：

- `psd-tools 1.8.37` 不会再强依赖 `scipy`
- `tools/build_exe.py` 直接从仓库源码打包，不要求你先执行 `pip install -e .`
- 所以对 x86 来说，手动装运行依赖比装整个项目更稳

## 构建命令

x64：

```powershell
py -3.14-64 tools/build_exe.py --arch x64
```

x86：

```powershell
py -3.14-32 tools/build_exe.py --arch x86
```

自动按当前解释器位数：

```powershell
py -3.14 tools/build_exe.py --arch auto
```

## 这个脚本做了什么

- 入口指向 `src/psd2csd/cli.py`
- 自动把 `psd_tools` 收进去
- 自动把 `PIL` 收进去
- 自动把 `psd2csd` 子模块收进去
- 自动补 `aggdraw` 隐式导入

## 使用方式

打好包后，直接像命令行工具一样调用：

```powershell
.\dist\exe\x64\psd2csd.x64.exe input.psd --out ui.csd --res-dir res/ui
```

## 适用场景

`exe` 方案更适合：

- 独立运行
- 发给别人直接用
- 不想处理宿主程序里的 Python 嵌入路径

`dll` 方案更适合：

- 必须被 C# / C++ / 现有宿主程序直接调用

如果你的目标只是“在另一台机器上稳定跑”，通常 `exe` 会比嵌入式 `dll` 省事很多。
