import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# tests always use the test emails, never real Gmail
os.environ["MAIL_SOURCE"] = "local"
# run logs from tests go to a temp folder, not to logs/
import tempfile
os.environ["MAILMATE_LOGS"] = tempfile.mkdtemp()
