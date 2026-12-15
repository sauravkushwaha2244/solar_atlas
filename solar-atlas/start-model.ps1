param(
    [string]$Model = "$env:LOCALAPPDATA\surya-atlas-model\surya-4b-Q4_K_M.gguf",
    [string]$Server = "$env:LOCALAPPDATA\Programs\Ollama\lib\ollama\llama-server.exe",
    [int]$GpuLayers = 99,
    [int]$Context = 4096
)
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $Model -PathType Leaf)) { throw "Missing GGUF at $Model" }
if (!(Test-Path -LiteralPath $Server -PathType Leaf)) { throw 'Specify the CUDA llama-server executable with -Server.' }
$cuda = Join-Path (Split-Path $Server) 'cuda_v12'
if (Test-Path -LiteralPath "$cuda\ggml-cuda.dll") {
    $env:GGML_BACKEND_PATH = "$cuda\ggml-cuda.dll"
    $env:PATH = "$cuda;$env:PATH"
}
& $Server -m $Model --host 127.0.0.1 --port 8091 -c $Context -ngl $GpuLayers -np 1 --reasoning off
exit $LASTEXITCODE
