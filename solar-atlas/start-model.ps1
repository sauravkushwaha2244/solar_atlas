param(
    [string]$Model,
    [string]$Server = "$env:LOCALAPPDATA\Programs\Ollama\lib\ollama\llama-server.exe",
    [int]$GpuLayers = 99,
    [int]$Context = 4096,
    [string]$Adapter
)
$ErrorActionPreference = 'Stop'
$models = Join-Path $env:LOCALAPPDATA 'surya-atlas-model'
$evidence = Join-Path $PSScriptRoot 'models\surya-evidence-r16.gguf'
$options = @()
if (!$Model) {
    if (!$PSBoundParameters.ContainsKey('Adapter') -and (Test-Path -LiteralPath $evidence -PathType Leaf)) {
        $Adapter = $evidence
    }
    if ($Adapter) {
        $Model = Join-Path $PSScriptRoot 'models\qwen3-4b-Q4_K_M.gguf'
        if (!(Test-Path -LiteralPath $Model -PathType Leaf)) {
            $Model = Join-Path $models 'qwen3-4b-Q4_K_M.gguf'
        }
    } else {
        $Model = Join-Path $models 'surya-4b-Q4_K_M.gguf'
    }
}
if ($Adapter) {
    if (!(Test-Path -LiteralPath $Adapter -PathType Leaf)) { throw "Missing GGUF adapter at $Adapter" }
    if ((Split-Path $Model -Leaf) -eq 'surya-4b-Q4_K_M.gguf') {
        throw 'Use the unmodified Qwen3 base with a separate adapter.'
    }
    $options = @('--lora', $Adapter, '--alias', 'surya-evidence,local')
    Write-Host "Loading adapter $Adapter on $Model"
}
if (!(Test-Path -LiteralPath $Model -PathType Leaf)) { throw "Missing GGUF at $Model" }
if (!(Test-Path -LiteralPath $Server -PathType Leaf)) { throw 'Specify the CUDA llama-server executable with -Server.' }
$cuda = Join-Path (Split-Path $Server) 'cuda_v12'
if (Test-Path -LiteralPath "$cuda\ggml-cuda.dll") {
    $env:GGML_BACKEND_PATH = "$cuda\ggml-cuda.dll"
    $env:PATH = "$cuda;$env:PATH"
}
& $Server -m $Model --host 127.0.0.1 --port 8091 -c $Context -ngl $GpuLayers -np 1 --reasoning off @options
exit $LASTEXITCODE
