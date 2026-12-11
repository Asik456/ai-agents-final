import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# tests always use the test emails, never real Gmail
os.environ["MAIL_SOURCE"] = "local"
