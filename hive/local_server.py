"""Run a free local model as an OpenAI-compatible server (llama.cpp), memory-lean.

llama.cpp normally "repacks" CPU weights into a faster layout, which keeps a second full copy
of the model in RAM. On machines where the model barely fits, that kills the process, so
repacking is disabled here and the weights stay memory-mapped from disk.

  python -m hive.local_server --model /home/user/models/<file>.gguf --model_alias local --port 8080
"""
import sys

import llama_cpp.llama_cpp as ll

_default = ll.llama_model_default_params


def _lean_params():
    p = _default()
    p.use_extra_bufts = False
    return p


ll.llama_model_default_params = _lean_params

if __name__ == "__main__":
    from llama_cpp.server.__main__ import main
    sys.argv[0] = "llama_cpp.server"
    main()
