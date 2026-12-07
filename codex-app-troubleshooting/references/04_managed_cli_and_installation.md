# App 更新后找不到 CLI、安装失败与版本定位

若症状是“更新没完成、打开像旧版”、配套主运行环境下载失败或下载缓存占满磁盘，先读 [15：Windows 更新与运行环境下载](15_windows_updates_and_runtime_downloads.md)，区分 App 包与运行环境；本篇主要处理 CLI 定位和安装渠道。

## `Unable to locate the Codex CLI binary`

历史案例在 App 更新后、Agent Environment 已选择 WSL 时出现该错误。不能因为 WSL 终端里的 `codex` 能用，就认为桌面 App 的 CLI 路径正确。

| 组件 | 历史安装位置示例 | 调用者 |
| --- | --- | --- |
| Windows npm CLI | `%APPDATA%\npm\codex`、`codex.cmd` | Windows 终端 |
| WSL 用户安装的 Linux CLI | `$HOME/.nvm/versions/node/[NODE_VERSION]/bin/codex` 或 `$HOME/.local/bin/codex` | WSL 交互式终端 |
| App 管理的 WSL 启动入口 | `%USERPROFILE%\.codex\bin\wsl\[MANAGED_ID]\codex` | 桌面 App 的 WSL 启动链 |

- 原记录把第三项称为“WSL Wrapper”；另一次检查发现它实际是官方 ELF 二进制。**名称不证明文件类型**，需要查看真实文件、启动日志和当前版本实现。
- 更新可能使旧 managed ID 失效，或让 `CODEX_CLI_PATH` 继续指向已经不存在的目录。
- 将 App 的 Linux 入口误指向 Windows npm shim，可能产生 `.cmd` 语法错误；指向依赖未加载 nvm 的用户 CLI，则可能出现 `node not found`。
- 不改写 App 管理的二进制来注入代理。App 会自行恢复或替换它，手工包装可能留下 `codex.real`、失效 wrapper 或与版本不匹配的入口。

## 核验与精确修复

在 Windows PowerShell 查看 override 和实际入口，不输出其他环境：

```powershell
[Environment]::GetEnvironmentVariable('CODEX_CLI_PATH', 'User')
Get-ChildItem -LiteralPath "$env:USERPROFILE\.codex\bin\wsl" -Filter codex -Recurse |
    Select-Object FullName, Length, LastWriteTime
```

1. 根据 App 日志中的 `spawnCommand=wsl.exe`、`executablePath` 和当前 agent 模式确定应使用哪个入口；不要只按“最后修改时间最大”选一个。
2. 验证 Windows 路径存在，在对应 WSL 环境检查文件类型及该入口的 `--version`；记录 App 版本与终端 CLI 版本。
3. 备份原 `CODEX_CLI_PATH` 的用户值。优先让当前 App 自己恢复正确入口；若对应版本确实需要 override，再将其设为刚核实的 App 管理入口。

```powershell
$cliPath = '[VERIFIED_WINDOWS_PATH_TO_APP_MANAGED_WSL_CODEX]'
if (-not (Test-Path -LiteralPath $cliPath -PathType Leaf)) { throw 'CLI entry does not exist' }
[Environment]::SetEnvironmentVariable('CODEX_CLI_PATH', $cliPath, 'User')
```

原案例也使用过 CMD：`setx CODEX_CLI_PATH "[VERIFIED_PATH]"`。`setx` 影响后续进程；同一个旧 CMD 中 `echo %CODEX_CLI_PATH%` 不能证明新值已继承。检查注册表用户值、重新启动的目标 App 环境及实际启动日志。

- 只有目标 App 无受保护活动任务时才正常退出并重开；不杀独立 CLI、远端 app-server 或整个 WSL。
- 若失败，恢复本次备份的 override；原值不存在时移除用户覆盖。不能把旧 managed ID 写成所有机器的固定路径。
- 原始问题线索：[openai/codex issue 16408](https://github.com/openai/codex/issues/16408)。issue 是历史排障线索，不保证当前所有版本仍有同一缺陷。

## CLI 安装渠道、PATH 与升级

先看位置和版本，再按**原安装渠道**处理；不能从 App 故障推导必须升级系统里所有 CLI。

```bash
command -v codex
type -a codex
ls -l "$(type -P codex)"
codex --version
codex --help
npm root -g
```

Windows PowerShell 对照：

```powershell
(Get-Command codex).Source
Get-Command codex -All | Select-Object Source
codex --version
```

| 安装渠道 | 常见位置 | 原记录中的更新方法 |
| --- | --- | --- |
| npm | `.../lib/node_modules/@openai/codex/bin/codex.js` 或 Windows npm shim | `npm install -g @openai/codex`，指定最新 tag 时用 `@latest` |
| Linux standalone | `$HOME/.codex/packages/standalone/current/bin/codex` | 下载并审查官方 `https://chatgpt.com/codex/install.sh` 后执行 |
| Windows standalone | `%LOCALAPPDATA%\Programs\OpenAI\Codex\bin\codex.exe` | 下载并审查官方 `https://chatgpt.com/codex/install.ps1` 后执行 |

- `codex update` 是原记录中的统一更新入口，必须先从**已安装版本**的 `--help` 确认存在；不支持时回到原渠道，不能反复运行不存在的子命令。
- 原记录使用 `curl -fsSL ... | sh`、`powershell -ExecutionPolicy Bypass -c "irm ... | iex"`；保留其安装来源，但推荐先下载、检查脚本再运行。Bypass 若确有必要只限该进程，不能顺手修改永久 ExecutionPolicy。
- npm 安装路径可能属于 conda 或 nvm 环境；切换环境后找不到命令，不等于包被删除。检查 `node`、`npm`、`codex` 是否属于同一运行环境。
- npm 403、安装脚本 403 和 GitHub 匿名 API 限额是不同分支。原记录尝试过换 VPN 节点；先检查响应来源和限额 headers，网络切换只是用户允许时的诊断，不是通用修复。
- npm 安装或更新慢、下载卡住时，读取 [18：npm 安装下载排障](18_slow_npm_installation.md)。先对照 registry 元数据、平台包下载和本地安装三个阶段，再按证据临时选择可信镜像、检查代理或处理残留。
- 安装成功后执行 `hash -r`、`command -v codex`、`codex --version`，并核对 App 实际入口；终端 CLI 更新不等于 App 内置版本更新。

## Windows CLI 的 daemon 启动报错

原生 Windows 下运行 `codex`、`codex resume` 或 `codex fork` 时，如果出现 `failed to open daemon process` 和 `Access is denied` / `拒绝访问 (os error 5)`，先记下 `Get-Command codex` 和 `codex --version` 的结果。需要立即继续工作时，可在原命令上加 `--no-daemon`，保留 `resume` 或 `fork` 的原有参数，例如 `codex resume --last --no-daemon`。这次运行会绕过共享后台。参考 [CLI 命令文档](https://learn.chatgpt.com/docs/developer-commands?surface=cli)。

### 核对 PID 记录

Windows 可能把旧 daemon 的 PID 分配给别的进程。如果当前用户无法打开该进程用于识别，受影响版本会在比对启动时间前返回错误 5。仅凭错误码或进程路径不可读，无法判断记录是否过期。参考 [0.174.0 的 Windows 进程检查](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/app-server-daemon/src/backend/windows.rs)、[PID 校验](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/app-server-daemon/src/backend/pid.rs)及 [上游案例 #54569](https://github.com/openai/codex/issues/54569)。

在原启动用户的 PowerShell 中读取记录，优先使用故障入口继承的 `CODEX_HOME`。以下命令展示记录和实际进程的创建时间，均使用 Windows FILETIME。CIM 的时间精度是微秒，FILETIME 的单位是 100 纳秒。

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$daemonDir = Join-Path $codexHome 'app-server-daemon'
$pidRecords = @{}

foreach ($name in 'daemon.pid', 'daemon-updater.pid') {
    $path = Join-Path $daemonDir $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf -ErrorAction Stop)) { continue }

    $recordJson = Get-Content -LiteralPath $path -Raw -ErrorAction Stop
    $record = $recordJson | ConvertFrom-Json -ErrorAction Stop
    $recordedPid = 0
    if (-not [int]::TryParse([string]$record.pid, [ref]$recordedPid) -or $recordedPid -le 0) {
        throw "Invalid PID in $name"
    }

    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $recordedPid" -ErrorAction Stop
    $pidRecords[$name] = $recordJson
    [pscustomobject]@{
        File = $name
        Pid = $recordedPid
        RecordedStart = $record.processStartTime
        ProcessFound = [bool]$process
        ProcessName = $process.Name
        ActualStart = if ($process.CreationDate) { $process.CreationDate.ToFileTimeUtc() }
    }
}
```

- **已过期**：成功查询后找不到该 PID，或者它已属于其他程序，或者两个有效启动时间相差至少 10 个 FILETIME 单位（1 微秒）。可能同时存在多条过期记录，逐条确认。
- **身份不明或仍有效**：查询失败或证据不足时保留记录。如果 PID 和启动时间仍与活动 Codex 后台一致，核对终端和后台的用户身份及提权状态。不要通过终止 PID 指向的进程来处理这类错误。

### 备份并验证普通启动

暂停对此共享后台的其他启动与重试，临近操作时再核对一次 PID。把下例中的文件名单改为实际确认过期的记录。若记录在核对后变化，重新取证。

```powershell
$confirmedStale = @('daemon.pid')  # 仅列出已确认过期的文件
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
foreach ($name in $confirmedStale) {
    $path = Join-Path $daemonDir $name
    if (-not $pidRecords.ContainsKey($name) -or
        (Get-Content -LiteralPath $path -Raw -ErrorAction Stop) -cne $pidRecords[$name]) {
        throw "PID record changed or was not inspected: $name"
    }
}
foreach ($name in $confirmedStale) {
    Rename-Item -LiteralPath (Join-Path $daemonDir $name) -NewName "$name.stale-$stamp" -ErrorAction Stop
}
```

保留改名后的备份。操作范围仅限这两种 PID 记录，保护 `app-server-control`、已安装的托管包、认证、配置和会话数据库。

按本机 `codex app-server daemon --help` 确认子命令。依次运行 `codex app-server daemon start` 和 `codex app-server daemon version`，确认返回 `status: running`，再用原入口及原参数启动一次，省略 `--no-daemon`。如果启动仍失败，保留备份并查看新错误与新 PID 记录，避免覆盖新记录或扩大清理。没有 `start` 子命令时，直接用原入口验收。

Windows standalone CLI `0.174.0` 的实测中，一条记录已无对应进程，另一条 PID 已被其他程序复用。改名备份两条记录后，共享后台恢复运行，普通 `codex` 进入交互界面。这项操作修复当时的本地状态。上游仍可能在以后出现同类过期记录，复发时重新核对。

## WSL npm 全局安装报 EACCES

- **先分清权限和下载失败**：`EACCES: permission denied, mkdir '/usr/local/lib/node_modules'` 指向全局安装目录的写权限；不是 npm registry、账号登录或 Codex token 失效。先检查 `node --version`、`npm --version`、`npm config get prefix` 和当前运行环境。
- **用户级全局安装**：若系统 Node/npm 的 prefix 指向管理员目录，可按 [npm 官方 EACCES 指引](https://docs.npmjs.com/resolving-eacces-permissions-errors-when-installing-packages-globally)选择用户目录。`npm -g` 在该用户的各项目中可用，不等于给所有系统用户共享安装；用户明确需要后者时再按系统管理方案处理。
- **变更范围**：先备份用户 `~/.npmrc`，记录原 prefix 及是否存在用户覆盖；修改 prefix 会影响该用户后续的其他全局 npm 安装。已使用 nvm/conda 时先核对其管理方式，不盲目叠加一个冲突的 prefix。

```bash
npm config set prefix "$HOME/.local"
mkdir -p "$HOME/.local/bin"
npm install -g @openai/codex@latest
export PATH="$HOME/.local/bin:$PATH"
hash -r
command -v codex
codex --version
npm ls -g --depth=0
```

- **PATH 与验收**：将 PATH 配置合并到实际使用的 shell 启动文件，已有等效项不重复追加；核对当前 shell 和新交互 shell 都能运行 `codex --version`。本次安装样本为 CLI `0.167.0`，不是要求其他机器固定安装这个版本。
- **避免扩大修复**：不要为一个用户目录权限错误递归修改 `/usr/local` 权限或默认执行 `sudo npm install`。回滚恢复本次 npm 配置与 PATH 变更；原来没有 prefix 覆盖时只撤回本次覆盖，不删除其他全局包。

## Microsoft Store 下载失败的历史分支

原记录顺序是：Microsoft Store 无法下载 → 关闭 VPN 测试 → 管理员 PowerShell 执行 `netsh winsock reset` → 重启设备 → 下载恢复。

- 这是历史上有效的网络修复链，不是 Codex 登录失败的默认操作。
- `netsh winsock reset` 与整机重启会影响网络和正在运行的会话。只有已经定位到 Windows 网络栈问题、用户授权该中断范围且已保存工作时才执行。
- 优先检查 Store 自身错误、系统时间、代理和实际网络；不中断任务的要求优先于这条历史方案。
- 原始参考：[Microsoft Store 社区问答](https://learn.microsoft.com/zh-cn/answers/questions/3838117/microsoft-store)。社区经验不等于产品修复承诺。
- 原记录安装后把 agent 和集成终端都设为 WSL；这是目标工作流，不是 Windows App 的安装前提。当前产品也支持原生 Windows，两个设置需要分别核实。
