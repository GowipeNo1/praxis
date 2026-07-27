# Eldrion demo runner — drives the recorded terminal beats.
# Throwaway harness for the YC demo capture. Not part of the product.
# ponytail: fake-typing + sleeps, because computer-use cannot type into a terminal
# (tier "click"). Swap for real keystrokes if that restriction ever lifts.
#
# NOTE: uses `praxis build --docs . --code .`, never bare `praxis build` —
# the bare workspace flow hangs with no output (found during the dry run).

$Host.UI.RawUI.WindowTitle = "Eldrion Demo"
$ErrorActionPreference = "Continue"

# Large console font — the capture gets scaled down to 1080p, and at the default
# size the text is ~10px and unreadable on a phone. ponytail: P/Invoke because
# PowerShell has no native console-font API.
$sig = @'
using System;
using System.Runtime.InteropServices;
public static class CF {
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
  public struct FONTINFOEX {
    public int cbSize; public int nFont; public short dimX; public short dimY;
    public int FontFamily; public int FontWeight;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string FaceName;
  }
  [DllImport("kernel32.dll", SetLastError=true)]
  public static extern IntPtr GetStdHandle(int h);
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  public static extern bool SetCurrentConsoleFontEx(IntPtr h, bool max, ref FONTINFOEX f);
  public static void Set(short size, string face) {
    var f = new FONTINFOEX();
    f.cbSize = Marshal.SizeOf(typeof(FONTINFOEX));
    f.dimX = 0; f.dimY = size; f.FontFamily = 54; f.FontWeight = 400; f.FaceName = face;
    SetCurrentConsoleFontEx(GetStdHandle(-11), false, ref f);
  }
}
'@
Add-Type -TypeDefinition $sig -ErrorAction SilentlyContinue
try { [CF]::Set(30, "Consolas") } catch {}

# Small window => content overflows and the console genuinely scrolls, instead of
# drifting down a mostly-empty maximized screen. Pinned to 0,0 so the capture can
# crop a fixed rectangle.
$wp = @'
using System; using System.Runtime.InteropServices;
public static class WPOS {
  [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int cx, int cy, uint f);
  public static void Move() { SetWindowPos(GetConsoleWindow(), IntPtr.Zero, 0, 0, 0, 0, 0x0001 | 0x0004); }
}
'@
Add-Type -TypeDefinition $wp -ErrorAction SilentlyContinue
try { $Host.UI.RawUI.BufferSize = New-Object Management.Automation.Host.Size(104, 3000) } catch {}
try { $Host.UI.RawUI.WindowSize = New-Object Management.Automation.Host.Size(104, 20) } catch {}
try { [WPOS]::Move() } catch {}
Start-Sleep -Milliseconds 400


$SKILL = "adr-0001-faithfulness-select-not-generate-md"
$CERT  = "$env:USERPROFILE\.praxis\skills\certified\$SKILL.md"

function Type-Cmd([string]$cmd, [int]$pause = 2, [scriptblock]$Exec = $null) {
    Write-Host ""
    Write-Host -NoNewline "PS> " -ForegroundColor DarkGray
    foreach ($ch in $cmd.ToCharArray()) {
        Write-Host -NoNewline $ch -ForegroundColor White
        Start-Sleep -Milliseconds 18
    }
    Write-Host ""
    Start-Sleep -Milliseconds 300
    if ($Exec) { & $Exec } else { Invoke-Expression $cmd }
    Start-Sleep -Seconds $pause
}

function Beat([string]$n, [string]$text) {
    Write-Host ""
    Write-Host "  $n  $text" -ForegroundColor Cyan
    Start-Sleep -Milliseconds 1600
}

Clear-Host
Write-Host ""
Write-Host "   ELDRION" -ForegroundColor White
Write-Host "   Your company, compiled." -ForegroundColor Gray
Write-Host ""
Write-Host "   Every rule quoted from its source. Approved by a named human." -ForegroundColor DarkGray
Start-Sleep -Seconds 3

Beat "1." "Compile the team's repo into a brain. Deterministic - zero model calls."
Type-Cmd "praxis build --docs . --code ." 3

Beat "2." "Draft rules from the team's own decisions. Every step must cite a source."
Type-Cmd "praxis skills draft --docs docs/adr --repo eldrion" 3

Beat "3." "Nothing was authored. Only quoted, and linked to the exact line."
Type-Cmd "Get-Content '$CERT' | Select-Object -Skip 12 -First 12" 6

Beat "4." "A named human certified it. That stamp is sealed inside the brain hash."
Type-Cmd "Get-Content '$CERT' -TotalCount 6 | Select-String 'approved_by|approved_at'" 5

Beat "5." "An agent fetches it over MCP - real JSON-RPC, the same wire any IDE uses."
$rpc = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"skills","arguments":{"name":"' + $SKILL + '.md"}}}'
$rpcFile = Join-Path $env:TEMP "eldrion_rpc.jsonl"
Set-Content -Path $rpcFile -Value $rpc -Encoding ascii
$show = {
    # Get-Content closes stdin cleanly; piping a variable can leave `praxis mcp`
    # waiting for more input and producing nothing.
    $raw = (Get-Content $rpcFile | praxis mcp 2>$null) -join "`n"
    foreach ($line in ($raw -split '\\n')) {
        if ($line -match 'verbatim spans' -or $line -match 'evidence\]\(ADR-0001') {
            Write-Host ("  " + $line.Trim())
        }
    }
}
Type-Cmd "praxis mcp  <-- tools/call skills  (real JSON-RPC over stdio)" 6 $show

Beat "6." "The proof: that rule is byte-identical to line 13 of the source file."
Type-Cmd "Get-Content docs\adr\ADR-0001-faithfulness-select-not-generate.md | Select-Object -Index 12" 5

Beat "7." "Push the sealed brain to the cloud. The local copy is deleted."
Type-Cmd "praxis push" 5

Write-Host ""
Write-Host "   Compiled locally. Certified by a human. Served to every agent." -ForegroundColor White
Write-Host "   ELDRION - one brain per team." -ForegroundColor Gray
Write-Host ""
Start-Sleep -Seconds 4
