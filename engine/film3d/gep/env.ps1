$m='E:\Claude App\motor'
$env:UV_CACHE_DIR="$m\cache\uv"; $env:UV_PYTHON_INSTALL_DIR="$m\python"; $env:PIP_CACHE_DIR="$m\cache\pip"
$env:HF_HOME="$m\cache\hf"; $env:TORCH_HOME="$m\cache\torch"; $env:TEMP="$m\tmp"; $env:TMP="$m\tmp"
$env:UV_PYTHON_INSTALL_BIN='0'; $env:UV_PYTHON_INSTALL_REGISTRY='0'; $env:UV_NO_CONFIG='1'; $env:HF_HUB_DISABLE_TELEMETRY='1'
$env:PATH="$m\bin;$env:PATH"
