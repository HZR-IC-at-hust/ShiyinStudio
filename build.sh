set -eu
cd "$(dirname "$0")"
base=$(env/Scripts/python -c 'import sys,pathlib;print(pathlib.Path(sys.base_prefix).as_posix())')
export TCL_LIBRARY="$base/tcl/tcl8.6" TK_LIBRARY="$base/tcl/tk8.6"
if [ ! -f inst.onnx ]; then
  curl -fL --retry 2 -o inst.onnx.part https://huggingface.co/notabilia/uvr5-models/resolve/main/UVR-MDX-NET-Inst_HQ_3.onnx
  mv inst.onnx.part inst.onnx
fi
env/Scripts/python -c "import hashlib,pathlib;assert hashlib.sha256(pathlib.Path('inst.onnx').read_bytes()).hexdigest()=='317554b07fe1ea5279a77f2b1520a41ea4b93432560c4ffd08792c30fddf9adc'"
env/Scripts/python -m PyInstaller --noconfirm --onefile -w --name 拾音Studio_录后混音版 --icon studio.ico --add-data 'studio.ico;.' --add-data 'inst.onnx;.' --add-data 'MODEL_LICENSE.txt;.' --collect-all av --collect-binaries onnxruntime --exclude-module sympy --distpath out studio.py
