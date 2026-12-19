"""Run Surya Evidence and the web app with a local llama-server."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from time import monotonic, sleep
from urllib.request import urlopen

from server import ThreadingHTTPServer, Web


def main():
    models = Path(__file__).resolve().parent / 'models'
    local = Path(os.environ['LOCALAPPDATA']) if os.environ.get('LOCALAPPDATA') else None
    bundled = local / 'Programs/Ollama/lib/ollama/llama-server.exe' if local else None
    base = models / 'qwen3-4b-Q4_K_M.gguf'
    if local and not base.is_file():
        base = local / 'surya-atlas-model' / base.name
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', default=str(bundled) if bundled and bundled.is_file() else 'llama-server')
    parser.add_argument('--base', type=Path, default=base)
    parser.add_argument('--gpu-layers', type=int, default=99)
    args = parser.parse_args()
    executable = shutil.which(args.server)
    if not executable:
        raise SystemExit('Install llama-server on PATH or pass --server with its location.')
    server = Path(executable).resolve()
    base = args.base.expanduser().resolve()
    adapter = models / 'surya-evidence-r16.gguf'
    for path in (server, base, adapter):
        if not path.is_file():
            raise SystemExit(f'Missing {path}')

    env = os.environ.copy()
    cuda = server.parent / 'cuda_v12'
    if (cuda / 'ggml-cuda.dll').is_file():
        env['GGML_BACKEND_PATH'] = str(cuda / 'ggml-cuda.dll')
        env['PATH'] = str(cuda) + os.pathsep + env['PATH']
    endpoint = 'http://127.0.0.1:8091'
    os.environ.update(SOLAR_MODEL='surya-evidence', SOLAR_LLM_URL=endpoint + '/v1/chat/completions')
    command = [server, '-m', base, '--lora', adapter, '--alias', 'surya-evidence,local',
               '--host', '127.0.0.1', '--port', '8091', '-c', '4096',
               '-ngl', str(args.gpu_layers), '-np', '1']
    with ThreadingHTTPServer(('127.0.0.1', 3000), Web) as app:
        model = subprocess.Popen(command, env=env)
        try:
            deadline = monotonic() + 120
            while model.poll() is None and monotonic() < deadline:
                try:
                    with urlopen(endpoint + '/lora-adapters', timeout=2) as response:
                        active = json.load(response)
                except OSError:
                    sleep(.5)
                    continue
                if len(active) != 1 or Path(active[0]['path']) != adapter or active[0]['scale'] != 1:
                    raise SystemExit('Unexpected adapter on port 8091.')
                break
            else:
                raise SystemExit('Model failed to start. Check port 8091 and GPU memory.')
            print('Surya Evidence is ready at http://127.0.0.1:3000', flush=True)
            app.timeout = 1
            while model.poll() is None:
                app.handle_request()
            raise SystemExit('Model server stopped.')
        except KeyboardInterrupt:
            pass
        finally:
            if model.poll() is None:
                model.terminate()
            model.wait()


if __name__ == '__main__':
    main()
