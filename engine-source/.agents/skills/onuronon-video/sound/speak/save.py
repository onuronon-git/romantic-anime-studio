import subprocess
from google.colab import files
subprocess.run("cd /content/work && rm -f /content/NAME.zip && zip -qr /content/NAME.zip result voice", shell=True, check=True)
files.download("/content/NAME.zip")
print("Saved as NAME.zip. When you are finished: menu Runtime > Disconnect and delete runtime.")
