# Eldrion demo — closing beat: a real agent using the certified skill.
# Throwaway capture harness, same as demo_runner.ps1.

$Host.UI.RawUI.WindowTitle = "Eldrion Demo"
$ErrorActionPreference = "Continue"

# Large console font — see demo_runner.ps1 for why.
$sig = @'
using System;
using System.Runtime.InteropServices;
public static class CF2 {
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
try { [CF2]::Set(30, "Consolas") } catch {}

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


function Type-Cmd([string]$cmd, [int]$pause = 2) {
    Write-Host ""
    Write-Host -NoNewline "PS> " -ForegroundColor DarkGray
    foreach ($ch in $cmd.ToCharArray()) {
        Write-Host -NoNewline $ch -ForegroundColor White
        Start-Sleep -Milliseconds 16
    }
    Write-Host ""
    Start-Sleep -Milliseconds 300
    Invoke-Expression $cmd
    Start-Sleep -Seconds $pause
}

Clear-Host
Write-Host ""
Write-Host "   8.  Now a real agent uses it." -ForegroundColor Cyan
Write-Host ""
Write-Host "   Claude Code, connected to the Eldrion brain over MCP." -ForegroundColor Gray
Write-Host "   The brain is in the cloud. Nothing is stored on this machine." -ForegroundColor DarkGray
Start-Sleep -Seconds 4

$q = 'Use the praxis-company-brain skills tool to read our certified faithfulness skill. Quote the rule about verbatim spans and give its exact source citation. Be brief.'
Type-Cmd "claude -p '$q' --permission-mode bypassPermissions" 8

Write-Host ""
Write-Host "   The agent did not guess. It quoted a rule a named human certified," -ForegroundColor Cyan
Write-Host "   and told you the exact line it came from." -ForegroundColor Cyan
Write-Host ""
Write-Host "   ELDRION - your company, compiled." -ForegroundColor White
Write-Host ""
Start-Sleep -Seconds 5
