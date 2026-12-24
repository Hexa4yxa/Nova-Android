# NOVA dual-device recovery — 2026-12-24

Verified from terminal screenshots, not a full device backup.
- Redmi 15: Gemma 4 E2B IT Q4_K_M in Download/NOVA-Models; llama-server on loopback port 8081, CPU 4 threads, context 2048. Health and chat completion succeeded. Reasoning can consume output budget; final content may be empty if truncated. Observed about 6.8 tokens/s in one test.
- Redmi 9: Qwen GGUF in ~/models/qwen.gguf; llama-server port 8081, CPU 4 threads, context 2048, one parallel slot, authenticated LAN access. Streaming test completed with DONE, about 16.4 tokens/s in that test. Use current LAN IP, not a hardcoded address. Keep API keys private and rotate exposed keys.
- Orchestrator ~/nova_dual.py on Redmi 15: Gemma proposes, Qwen critiques, Gemma revises; three test cycles. Earlier empty Gemma output and generic critic response; remote request timed out after 90s before server restart. End-to-end success not yet verified. Use streaming, explicit deadlines, nonempty final content checks, clear task/idea labels, and bounded retries. Save logs without secrets.
- Keep servers in separate Termux sessions; Ctrl-C in server session stops it. Test each endpoint separately before orchestrator.
- Recovery: install trusted Termux and llama.cpp, restore verified project files selectively, reinstall models if needed. Do not automatically restore all old app settings or credentials. Revalidate each server and then dual loop.
- Existing GENESIS and RPG projects are separate; do not overwrite them. Local saves, APK signing material, models and Termux home require independent private backup; this document does not contain them.
