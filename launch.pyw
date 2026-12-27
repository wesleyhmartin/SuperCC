"""Windows GUI entry point."""
from app import MainFrame, wx
from pathlib import Path
import sys
from engine import evaluate

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        assert abs(evaluate("1 [base] - (base * 0.2)")[0] - 0.8) < 1e-12
        assert Path(__file__).with_name("DOCS.md").is_file()
        application = wx.App(False)
        window = MainFrame()
        window.Destroy()
        sys.exit(0)
    application = wx.App(False)
    window = MainFrame()
    window.Show()
    application.MainLoop()
