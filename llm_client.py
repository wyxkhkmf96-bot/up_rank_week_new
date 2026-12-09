"""LLM 调用封装：通过本机 Claude Code 命令行（claude -p）无界面调用模型。

2026-12-09 起替代 bxk 接口（kid 1081）。bxk 的问题：服务端累积会话上下文导致
"上下文token数超出限制"、长 prompt 返回模型自我介绍、接口频繁超时。

每次调用都是独立进程 + 全新会话，互不累积上下文：
- --tools ""            禁用全部工具，模型只能读 prompt、输出文字
- --strict-mcp-config   不加载任何 MCP 服务
- --no-session-persistence  会话不落盘
- 在空的临时目录里运行，读不到工作区文件
认证走用户级 ~/.claude/settings.json 里的网关配置（计划任务以登录用户身份运行，同样可用）。
"""
import json
import os
import subprocess
import tempfile
import time

DEFAULT_MODEL = 'claude-sonnet-5-5'  # 公司网关上默认的 claude-sonnet-4-6 无权限，必须显式指定

_GARBAGE = ('anthropic', "i'm claude", 'i am claude', 'my name is claude',
            'ai assistant', 'language model')


def _claude_exe():
    p = os.environ.get('CLAUDE_EXE')
    if p and os.path.exists(p):
        return p
    p = os.path.join(os.environ.get('APPDATA', ''), 'npm', 'node_modules',
                     '@anthropic-ai', 'claude-code', 'bin', 'claude.exe')
    if os.path.exists(p):
        return p
    raise FileNotFoundError('找不到 claude.exe，可用环境变量 CLAUDE_EXE 指定路径')


def is_garbage(text):
    low = (text or '').lower()
    return any(p in low for p in _GARBAGE)


def call_llm(prompt, system=None, model=DEFAULT_MODEL, timeout=300, max_retries=3):
    """返回 (ok, text)。ok=False 时 text 是以 '[API错误]' 或 '[异常]' 开头的错误说明。"""
    cmd = [_claude_exe(), '-p', '--model', model, '--tools', '',
           '--strict-mcp-config', '--no-session-persistence', '--output-format', 'json']
    if system:
        cmd += ['--system-prompt', system]
    last_err = '[异常] 未知错误'
    for attempt in range(1, max_retries + 1):
        try:
            with tempfile.TemporaryDirectory(prefix='llm_') as cwd:
                proc = subprocess.run(cmd, input=prompt.encode('utf-8'), cwd=cwd,
                                      capture_output=True, timeout=timeout)
            out = proc.stdout.decode('utf-8', errors='replace').strip()
            try:
                obj = json.loads(out)
            except ValueError:
                err = proc.stderr.decode('utf-8', errors='replace').strip()
                last_err = f'[API错误] exit={proc.returncode} {(out or err)[:200]}'
            else:
                text = (obj.get('result') or '').strip()
                if obj.get('is_error') or not text:
                    last_err = f'[API错误] {text[:200] or obj.get("subtype")}'
                elif is_garbage(text):
                    last_err = f'[API错误] 返回自我介绍: {text[:80]}'
                else:
                    return True, text
        except subprocess.TimeoutExpired:
            last_err = f'[超时] claude -p 超过 {timeout}s'
        except Exception as e:
            last_err = f'[异常] {e}'
        if attempt < max_retries:
            time.sleep(3 * attempt)
    return False, last_err
