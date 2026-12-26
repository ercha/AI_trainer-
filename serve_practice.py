from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
import ast
import importlib.util
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import tempfile

import exam_grading as grading
from reference_answers import get_reference_answer

ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "人工智能训练师三级素材" / "人工智能训练师三级上网素材"
EXAM_ROOT = ROOT / "_exam_workspace"
HISTORY_ROOT = ROOT / "_exam_history"
BEGINNER_GRADE_ROOT = ROOT / "_beginner_grades"
JUPYTER_PORT = 7001
BEGINNER_JUPYTER_PORT = 7002

BUNDLE_PRESETS = {
    "morning_abe": {
        "label": "省赛上午场（A+B+E 连考）",
        "duration_minutes": 150,
        "total_weight": 70,
        "slots": [
            {"code": "A", "name": "数据采集与处理", "weight": 20, "candidates": ["6.1.1", "6.1.2", "6.1.3", "6.1.4", "6.1.5", "6.1.6", "5.1.1"]},
            {"code": "B", "name": "传统机器学习与特征工程", "weight": 20, "candidates": ["6.2.1", "6.2.2", "6.2.3", "6.2.4", "6.2.5", "5.1.2"]},
            {"code": "E", "name": "智能体与系统综合应用", "weight": 30, "candidates": ["6.5.1", "6.5.2", "6.5.3", "6.5.4", "6.5.5", "6.5.6", "5.1.5"]},
        ],
    },
    "afternoon_cd": {
        "label": "省赛下午场（C+D 连考）",
        "duration_minutes": 150,
        "total_weight": 30,
        "slots": [
            {"code": "C", "name": "计算机视觉与深度学习", "weight": 15, "candidates": ["6.3.1", "6.3.2", "6.3.3", "6.3.4", "6.3.5", "6.3.6", "6.3.7", "5.1.3"]},
            {"code": "D", "name": "自然语言处理与文本分析", "weight": 15, "candidates": ["6.4.1", "6.4.2", "6.4.3", "6.4.4", "6.4.5", "6.4.6", "5.1.4"]},
        ],
    },
}

QUESTION_PROFILES = {qid: {"duration": grading.duration_minutes(qid), "checker": "reference_and_result"} for qid in grading.QIDS}

LOCK = threading.RLock()
ACTIVE_SESSION: dict | None = None
LAST_RESULT: dict | None = None
BEGINNER_JUPYTER_STATE: dict | None = None


class ApiError(Exception):
    def __init__(self, status: int, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.extra = extra or {}


def _now_ms() -> int:
    return int(time.time() * 1000)


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.35):
            return True
    except OSError:
        return False


def _safe_session(session: dict | None) -> dict | None:
    if not session:
        return None
    now = _now_ms()
    bundle_items = [
        {k: v for k, v in item.items() if k != "initial_files"}
        for item in session.get("bundle_items", [])
    ]
    return {
        "id": session["id"],
        "qid": session["qid"],
        "mode": session.get("mode", "single"),
        "mode_label": session.get("mode_label", ""),
        "closed_book": bool(session.get("closed_book", False)),
        "bundle_total_weight": session.get("bundle_total_weight"),
        "bundle_items": bundle_items,
        "workspace": str(session["workspace"]),
        "notebook": session["notebook"],
        "duration_minutes": session["duration_minutes"],
        "started_at_ms": session["started_at_ms"],
        "deadline_ms": session["deadline_ms"],
        "remaining_seconds": max(0, int((session["deadline_ms"] - now) / 1000)),
        "expired": now >= session["deadline_ms"],
        "jupyter_url": session.get("jupyter_url", ""),
        "submitted": bool(session.get("submitted")),
    }


def _stop_jupyter(session: dict | None) -> None:
    if not session:
        return
    proc = session.get("_process")
    if proc and proc.poll() is None:
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=8,
                )
            else:
                proc.terminate()
                proc.wait(timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    log_handle = session.get("_log_handle")
    if log_handle:
        try:
            log_handle.close()
        except Exception:
            pass


def _read_log_tail(path: Path, max_chars: int = 5000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[-max_chars:]
    except Exception:
        return ""


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _list_relative_files(folder: Path) -> set[str]:
    result = set()
    for p in folder.rglob("*"):
        if p.is_file():
            result.add(p.relative_to(folder).as_posix())
    return result


def _strip_notebook_hints(notebook_path: Path) -> int:
    """In closed-book mode, hide inline `# TODO ...: <hint>` descriptions while keeping code & blanks intact."""
    try:
        nb = json.loads(notebook_path.read_text(encoding="utf-8"))
    except Exception:
        return 0
    stripped = 0
    todo_re = re.compile(r"^(\s*#\s*TODO(?:\s+[\w\-\.]+)?)\s*[：:].*$")
    hint_re = re.compile(r"^\s*#\s*(?:提示|建议|步骤提示|思路提示|写法提示)[：:].*$")
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        raw = cell.get("source", [])
        lines = raw if isinstance(raw, list) else str(raw).splitlines(keepends=True)
        new_lines = []
        for line in lines:
            nl = "\n" if line.endswith("\n") else ""
            body = line[:-1] if nl else line
            m = todo_re.match(body)
            if m:
                new_lines.append(f"{m.group(1)}（闭卷模式已隐藏提示）{nl}")
                stripped += 1
            elif hint_re.match(body):
                stripped += 1
            else:
                new_lines.append(line)
        cell["source"] = new_lines
    if stripped:
        notebook_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    return stripped


def _select_bundle_slots(mode: str, requested_qids: list[str] | None = None) -> list[dict]:
    preset = BUNDLE_PRESETS.get(mode)
    if not preset:
        raise ApiError(400, f"不支持的考试模式：{mode}")
    selected = []
    req = [str(x).strip() for x in (requested_qids or []) if str(x).strip()]
    for idx, slot in enumerate(preset["slots"]):
        chosen = ""
        if idx < len(req) and re.fullmatch(r"\d+\.\d+\.\d+", req[idx]) and (SOURCE_ROOT / req[idx]).is_dir():
            chosen = req[idx]
        else:
            avail = [q for q in slot["candidates"] if (SOURCE_ROOT / q).is_dir()]
            if not avail:
                raise ApiError(404, f"模块 {slot['code']}（{slot['name']}）没有可用的题目素材，请先运行 生成竞赛强化训练.py")
            chosen = random.choice(avail)
        selected.append({
            "code": slot["code"],
            "name": slot["name"],
            "weight": slot["weight"],
            "qid": chosen,
        })
    return selected


def _stop_beginner_jupyter() -> None:
    global BEGINNER_JUPYTER_STATE
    if BEGINNER_JUPYTER_STATE:
        _stop_jupyter(BEGINNER_JUPYTER_STATE)
        BEGINNER_JUPYTER_STATE = None


def _beginner_jupyter_status() -> dict:
    with LOCK:
        state = BEGINNER_JUPYTER_STATE
        if state:
            proc = state.get("_process")
            if proc and proc.poll() is not None:
                _stop_beginner_jupyter()
        running = _port_open(BEGINNER_JUPYTER_PORT)
    return {
        "running": running,
        "port": BEGINNER_JUPYTER_PORT,
        "notebook_installed": importlib.util.find_spec("notebook") is not None,
        "url": f"http://127.0.0.1:{BEGINNER_JUPYTER_PORT}/tree/beginner_notebooks",
    }


def _start_beginner_jupyter(rel_path: str = "") -> dict:
    global BEGINNER_JUPYTER_STATE
    if importlib.util.find_spec("notebook") is None:
        raise ApiError(500, "当前 Python 环境未安装 Jupyter Notebook，请先运行 安装环境.bat")

    clean_rel = (rel_path or "beginner_notebooks").replace("\\", "/").lstrip("/")
    target = (ROOT / clean_rel).resolve()
    if not target.is_relative_to(ROOT.resolve()):
        raise ApiError(400, "目标路径越界")
    if not target.exists():
        raise ApiError(404, f"未找到目标文件或目录：{clean_rel}")
    url_path = quote(target.relative_to(ROOT.resolve()).as_posix(), safe="/")
    open_url = f"http://127.0.0.1:{BEGINNER_JUPYTER_PORT}/tree/{url_path}"

    with LOCK:
        if _port_open(BEGINNER_JUPYTER_PORT):
            return {"running": True, "port": BEGINNER_JUPYTER_PORT, "url": open_url}

        if BEGINNER_JUPYTER_STATE:
            _stop_beginner_jupyter()

        log_dir = ROOT / "_exam_workspace"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "beginner_jupyter.log"
        log_handle = open(log_path, "w", encoding="utf-8", errors="replace")
        cmd = [
            sys.executable,
            "-m",
            "notebook",
            "--no-browser",
            "--ServerApp.ip=127.0.0.1",
            f"--ServerApp.port={BEGINNER_JUPYTER_PORT}",
            "--ServerApp.port_retries=0",
            "--ServerApp.open_browser=False",
            f"--ServerApp.root_dir={ROOT}",
            "--ServerApp.allow_remote_access=False",
            "--IdentityProvider.token=",
            "--ServerApp.password=",
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        jupyter_env = os.environ.copy()
        existing_cfg = jupyter_env.get("JUPYTER_CONFIG_PATH", "").strip()
        jupyter_env["JUPYTER_CONFIG_PATH"] = str(ROOT) + (os.pathsep + existing_cfg if existing_cfg else "")
        jupyter_env["JUPYTERLAB_SETTINGS_DIR"] = str(ROOT / "jupyter_settings")
        proc = subprocess.Popen(
            cmd,
            cwd=ROOT,
            env=jupyter_env,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )
        state = {
            "port": BEGINNER_JUPYTER_PORT,
            "started_at_ms": _now_ms(),
            "_process": proc,
            "_log_handle": log_handle,
            "_log_path": log_path,
        }
        BEGINNER_JUPYTER_STATE = state

    deadline_wait = time.time() + 25
    while time.time() < deadline_wait:
        if proc.poll() is not None:
            tail = _read_log_tail(log_path)
            with LOCK:
                if BEGINNER_JUPYTER_STATE is state:
                    _stop_beginner_jupyter()
            raise ApiError(500, "零基础 Jupyter 启动失败", {"log": tail})
        if _port_open(BEGINNER_JUPYTER_PORT):
            return {"running": True, "port": BEGINNER_JUPYTER_PORT, "url": open_url}
        time.sleep(0.35)

    tail = _read_log_tail(log_path)
    with LOCK:
        if BEGINNER_JUPYTER_STATE is state:
            _stop_beginner_jupyter()
    raise ApiError(500, "等待零基础 Jupyter 启动超时", {"log": tail})


def _start_exam(qid: str = "", mode: str = "single", qids: list[str] | None = None, closed_book: bool = False) -> dict:
    global ACTIVE_SESSION

    mode = (mode or "single").strip().lower()
    if mode not in {"single", *BUNDLE_PRESETS.keys()}:
        raise ApiError(400, f"不支持的考试模式：{mode}")
    if importlib.util.find_spec("notebook") is None:
        raise ApiError(500, "当前 Python 环境未安装 Jupyter Notebook，请先运行 安装环境.bat")

    bundle_slots: list[dict] = []
    if mode == "single":
        if not re.fullmatch(r"\d+\.\d+\.\d+", qid or ""):
            raise ApiError(400, "题号格式不正确")
        source = SOURCE_ROOT / qid
        if not source.is_dir():
            raise ApiError(404, f"没有找到题目素材目录：{qid}")
    else:
        bundle_slots = _select_bundle_slots(mode, qids)

    with LOCK:
        if ACTIVE_SESSION and not ACTIVE_SESSION.get("submitted"):
            proc = ACTIVE_SESSION.get("_process")
            if proc and proc.poll() is None:
                raise ApiError(409, "已有模拟考试正在进行，请先提交当前考试", {
                    "session": _safe_session(ACTIVE_SESSION)
                })
            _stop_jupyter(ACTIVE_SESSION)
            ACTIVE_SESSION = None

        if _port_open(JUPYTER_PORT):
            raise ApiError(409, f"Jupyter 端口 {JUPYTER_PORT} 已被占用。请关闭其他 Jupyter 服务后再开始考试。")

        EXAM_ROOT.mkdir(parents=True, exist_ok=True)
        HISTORY_ROOT.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        slug = qid if mode == "single" else mode
        session_id = f"{stamp}_{slug}"
        workspace = EXAM_ROOT / session_id
        suffix = 1
        while workspace.exists():
            workspace = EXAM_ROOT / f"{session_id}_{suffix}"
            suffix += 1
        session_id = workspace.name

        bundle_items: list[dict] = []
        if mode == "single":
            shutil.copytree(SOURCE_ROOT / qid, workspace)
            initial_files = _list_relative_files(workspace)
            notebook = workspace / f"{qid}.ipynb"
            if not notebook.exists():
                notebooks = sorted(workspace.glob("*.ipynb"))
                if not notebooks:
                    shutil.rmtree(workspace, ignore_errors=True)
                    raise ApiError(404, f"素材目录中没有找到 .ipynb：{qid}")
                notebook = notebooks[0]
            if closed_book:
                _strip_notebook_hints(notebook)
            duration = grading.duration_minutes(qid)
            mode_label = ""
            bundle_total_weight = None
            first_rel = notebook.name
            display_qid = qid
            notebook_field = notebook.name
        else:
            workspace.mkdir(parents=True, exist_ok=True)
            preset = BUNDLE_PRESETS[mode]
            for slot in bundle_slots:
                sub_name = f"{slot['code']}_{slot['qid']}"
                sub_dir = workspace / sub_name
                shutil.copytree(SOURCE_ROOT / slot["qid"], sub_dir)
                sub_initial = sorted(_list_relative_files(sub_dir))
                nb = sub_dir / f"{slot['qid']}.ipynb"
                if not nb.exists():
                    cands = sorted(sub_dir.glob("*.ipynb"))
                    if not cands:
                        shutil.rmtree(workspace, ignore_errors=True)
                        raise ApiError(404, f"素材目录中没有找到 .ipynb：{slot['qid']}")
                    nb = cands[0]
                if closed_book:
                    _strip_notebook_hints(nb)
                bundle_items.append({
                    "code": slot["code"],
                    "name": slot["name"],
                    "qid": slot["qid"],
                    "weight": slot["weight"],
                    "subdir": sub_name,
                    "notebook": nb.name,
                    "rel_notebook": f"{sub_name}/{nb.name}",
                    "initial_files": sub_initial,
                })
            initial_files = _list_relative_files(workspace)
            duration = preset["duration_minutes"]
            mode_label = preset["label"]
            bundle_total_weight = preset["total_weight"]
            first_rel = bundle_items[0]["rel_notebook"]
            display_qid = mode.upper()
            notebook_field = first_rel

        started = _now_ms()
        deadline = started + duration * 60 * 1000
        meta = {
            "id": session_id,
            "qid": display_qid,
            "mode": mode,
            "mode_label": mode_label,
            "closed_book": bool(closed_book),
            "bundle_total_weight": bundle_total_weight,
            "bundle_items": bundle_items,
            "duration_minutes": duration,
            "started_at_ms": started,
            "deadline_ms": deadline,
            "notebook": notebook_field,
        }
        (workspace / "_exam_session.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        log_path = workspace / "jupyter.log"
        log_handle = open(log_path, "w", encoding="utf-8", errors="replace")
        cmd = [
            sys.executable,
            "-m",
            "notebook",
            "--no-browser",
            "--ServerApp.ip=127.0.0.1",
            f"--ServerApp.port={JUPYTER_PORT}",
            "--ServerApp.port_retries=0",
            "--ServerApp.open_browser=False",
            f"--ServerApp.root_dir={workspace}",
            "--ServerApp.allow_remote_access=False",
            "--IdentityProvider.token=",
            "--ServerApp.password=",
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        jupyter_env = os.environ.copy()
        existing_cfg = jupyter_env.get("JUPYTER_CONFIG_PATH", "").strip()
        jupyter_env["JUPYTER_CONFIG_PATH"] = str(ROOT) + (os.pathsep + existing_cfg if existing_cfg else "")
        jupyter_env["JUPYTERLAB_SETTINGS_DIR"] = str(ROOT / "jupyter_settings")
        proc = subprocess.Popen(
            cmd,
            cwd=workspace,
            env=jupyter_env,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )

        session = {
            **meta,
            "workspace": workspace,
            "initial_files": initial_files,
            "jupyter_url": f"http://127.0.0.1:{JUPYTER_PORT}/tree/{quote(first_rel, safe='/')}",
            "submitted": False,
            "_process": proc,
            "_log_handle": log_handle,
            "_log_path": log_path,
        }
        ACTIVE_SESSION = session

    deadline_wait = time.time() + 25
    while time.time() < deadline_wait:
        if proc.poll() is not None:
            tail = _read_log_tail(log_path)
            with LOCK:
                _stop_jupyter(session)
                if ACTIVE_SESSION is session:
                    ACTIVE_SESSION = None
            raise ApiError(500, "Jupyter Notebook 启动失败", {"log": tail})
        if _port_open(JUPYTER_PORT):
            return _safe_session(session)
        time.sleep(0.35)

    tail = _read_log_tail(log_path)
    with LOCK:
        _stop_jupyter(session)
        if ACTIVE_SESSION is session:
            ACTIVE_SESSION = None
    raise ApiError(500, "等待 Jupyter Notebook 启动超时", {"log": tail})


def _cell_source(cell: dict) -> str:
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else str(source or "")


def _is_effective_code_cell(cell: dict) -> bool:
    """Return True only for code cells that contain executable content.

    Empty cells and comment-only cells are ignored for the execution-score denominator,
    because Jupyter may legitimately leave their execution_count as None.
    """
    source = _cell_source(cell)
    try:
        tree = ast.parse(source)
        return any(not isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)) and
                   not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)) for node in tree.body)
    except SyntaxError:
        pass
    for line in source.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return True
    return False


def _collect_notebook_state(notebook: dict) -> dict:
    all_code_cells = [c for c in notebook.get("cells", []) if c.get("cell_type") == "code"]
    effective_cells = [c for c in all_code_cells if _is_effective_code_cell(c)]
    sources: list[str] = []
    saved_executed = 0
    saved_errors: list[dict] = []
    effective_ids = {id(c) for c in effective_cells}
    for index, cell in enumerate(all_code_cells, start=1):
        sources.append(_cell_source(cell))
        if id(cell) in effective_ids and cell.get("execution_count") is not None:
            saved_executed += 1
        for output in cell.get("outputs", []) or []:
            if output.get("output_type") == "error":
                saved_errors.append({
                    "cell": index,
                    "ename": output.get("ename", "Error"),
                    "evalue": output.get("evalue", ""),
                })
    return {
        "code_cells": effective_cells,
        "total_code_cells": all_code_cells,
        "code": "\n".join(sources),
        "saved_executed_cells": saved_executed,
        "saved_errors": saved_errors,
    }


def _check_user_behavior(notebook: dict) -> list[dict]:
    return grading.structure_checks("1.1.4", notebook)


def _auto_execute_notebook(workspace: Path, notebook_path: Path, qid: str = "") -> dict:
    # Recreate only original inputs, not saved student outputs: stale CSV/model files cannot earn points.
    with tempfile.TemporaryDirectory(prefix="trainer-grading-") as folder:
        run_dir = Path(folder)
        source = SOURCE_ROOT / qid
        original_files = _list_relative_files(source) if qid in grading.QIDS and source.is_dir() else set()
        for relative in original_files:
            current = workspace / relative
            if current.is_file() and not current.is_symlink() and not relative.endswith(".ipynb"):
                target = run_dir / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(current, target)
        run_path = run_dir / notebook_path.name
        shutil.copyfile(notebook_path, run_path)
        initial = _list_relative_files(run_dir)
        result = _execute_notebook(run_dir, run_path, qid)
        for relative in _list_relative_files(run_dir) - initial:
            generated = run_dir / relative
            target = (workspace / relative).resolve()
            if not generated.is_symlink() and target.is_relative_to(workspace.resolve()) and not relative.startswith(".ipynb_checkpoints/"):
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(generated, target)
        return result


def _execute_notebook(workspace: Path, notebook_path: Path, qid: str) -> dict:
    if importlib.util.find_spec("nbclient") is None or importlib.util.find_spec("nbformat") is None:
        return {
            "available": False,
            "executed_cells": 0,
            "successful_cells": 0,
            "effective_cells": 0,
            "errors": [],
            "engine_error": "未安装 nbclient/nbformat，无法执行自动运行验证",
        }

    try:
        import nbformat
        from nbclient import NotebookClient

        notebook = nbformat.read(str(notebook_path), as_version=4)
        run_book = deepcopy(notebook)
        all_code_cells = [c for c in run_book.cells if c.get("cell_type") == "code"]
        for cell in all_code_cells:
            cell["execution_count"] = None
            cell["outputs"] = []
        if qid == "5.1.3" or qid.startswith("6.3."):
            run_book.cells.insert(0, nbformat.v4.new_code_cell(grading.TRAINING_PROBE))
        run_book.cells.append(nbformat.v4.new_code_cell(grading.PROBE_SOURCE))

        kernel_name = (
            run_book.get("metadata", {})
            .get("kernelspec", {})
            .get("name", "python3")
        ) or "python3"
        resources = {"metadata": {"path": str(workspace)}}
        client = NotebookClient(
            run_book,
            timeout=90,
            kernel_name=kernel_name,
            allow_errors=True,
            resources=resources,
            record_timing=False,
        )
        client.execute()

        errors: list[dict] = []
        executed = 0
        successful = 0
        effective_count = 0
        for index, cell in enumerate(all_code_cells, start=1):
            if not _is_effective_code_cell(cell):
                continue
            effective_count += 1
            if cell.get("execution_count") is not None:
                executed += 1
            cell_errors = []
            for output in cell.get("outputs", []) or []:
                if output.get("output_type") == "error":
                    item = {
                        "cell": index,
                        "ename": output.get("ename", "Error"),
                        "evalue": output.get("evalue", ""),
                    }
                    errors.append(item)
                    cell_errors.append(item)
            if cell.get("execution_count") is not None and not cell_errors:
                successful += 1

        try:
            snapshot = grading.extract_snapshot(run_book.cells[-1])
            if snapshot:
                snapshot["execution_text"] = "\n".join(str(o.get("text", "")) for cell in all_code_cells for o in cell.get("outputs", []) if o.get("output_type") == "stream")[-12000:]
            validation = grading.result_checks(qid, workspace, snapshot)
            for output in run_book.cells[-1].get("outputs", []):
                if output.get("output_type") == "error":
                    validation.append({"label": "结果采集诊断", "ok": False, "kind": "result", "expected": "成功采集运行结果",
                                       "actual": f"{output.get('ename')}: {output.get('evalue')}"})
        except Exception as exc:
            validation = [{"label": "结果验收", "kind": "result", "ok": False,
                           "expected": "能够验证本次运行的计算和交付物", "actual": f"{type(exc).__name__}: {exc}"}]
        return {
            "available": True,
            "executed_cells": executed,
            "successful_cells": successful,
            "effective_cells": effective_count,
            "errors": errors,
            "engine_error": "",
            "result_checks": validation,
        }
    except Exception as exc:
        return {
            "available": True,
            "executed_cells": 0,
            "successful_cells": 0,
            "effective_cells": 0,
            "errors": [],
            "engine_error": f"{type(exc).__name__}: {exc}",
        }


def _analyze_notebook(session: dict) -> dict:
    workspace: Path = session["workspace"]
    notebook_path = workspace / session["notebook"]
    if not notebook_path.exists():
        raise ApiError(404, "考试 Notebook 文件不存在")

    try:
        notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ApiError(500, f"无法读取 Notebook：{exc}")

    state = _collect_notebook_state(notebook)
    code = state["code"]
    code_cells = state["code_cells"]
    placeholders = grading.placeholders(notebook)

    profile = QUESTION_PROFILES.get(session["qid"], {})
    structure = grading.structure_checks(session["qid"], notebook)
    auto = _auto_execute_notebook(workspace, notebook_path, session["qid"])
    results = auto.get("result_checks", [])
    if not results:
        results = [{"label": "实际结果验收", "kind": "result", "ok": False,
                    "expected": "本次运行的有效结果", "actual": auto.get("engine_error") or "没有结果验收证据"}]
    if (session["qid"].startswith(("1.1.", "2.1.", "2.2.", "3.2.", "6.1."))
            and results and all(x["ok"] for x in results)
            and placeholders == 0 and not auto["errors"] and not auto["engine_error"]):
        for item in structure:
            if not item["ok"]:
                item.update(ok=True, verified_by="result", hint="参考写法不同，但本次实际结果验收已通过。")
    checks = structure + results
    structural_score = round(30 * sum(x["ok"] for x in structure) / len(structure)) if structure else 0
    result_score = round(30 * sum(x["ok"] for x in results) / len(results))
    check_score = structural_score + result_score if profile else None
    placeholder_score = (15 if placeholders == 0 else max(0, 15 - placeholders * 3)) if code_cells else 0
    effective_count = len(code_cells)
    if auto["available"] and not auto["engine_error"]:
        run_score = round(15 * min(auto["successful_cells"], effective_count) / effective_count) if effective_count else 0
        error_score = 10 if effective_count and auto["successful_cells"] == effective_count and not auto["errors"] else 0
    else:
        run_score = 0
        error_score = 0
    subtotal = placeholder_score + run_score + error_score
    score = min(100, check_score + subtotal) if check_score is not None else None
    if not effective_count:
        score = 0 if profile else None
        check_score = 0 if profile else None
    # Full marks require all checks; rounding must not hide a single failed criterion.
    if score is not None and score == 100 and any(not x["ok"] for x in checks):
        score = 99
    score_note = "自动初评：提交时会重新执行 Notebook 验证；空白/纯注释代码 Cell 不参与执行率扣分；仅用于训练自检，不代表官方评分"
    if not profile:
        score_note += "。本题尚未配置关键代码规则，暂不评定总分；仅展示通用检查结果，不将未评估项目算作 0 分。"
    else:
        score_note += "。任务分由框架检查 30 分、实际结果及交付物验收 30 分构成；不是官方评分，也不保证任意等价算法都能自动识别。HTML、截图与书面报告按题面另行验收。"

    current_files = _list_relative_files(workspace)
    generated = sorted(
        p for p in current_files - session.get("initial_files", set())
        if not p.startswith(".ipynb_checkpoints/")
        and p not in {"jupyter.log", "_exam_session.json", "score.json"}
    )

    return {
        "score": score,
        "score_note": score_note,
        "score_status": "graded" if profile else "unconfigured",
        "grading_version": 2,
        "task_score_parts": {"structure": structural_score, "results": result_score},
        "generic_subtotal": subtotal,
        "checks": checks,
        "placeholders": placeholders,
        "code_cells": effective_count,
        "total_code_cells": len(state["total_code_cells"]),
        "saved_executed_cells": state["saved_executed_cells"],
        "saved_errors": state["saved_errors"],
        "auto_execution_available": auto["available"],
        "auto_executed_cells": auto["executed_cells"],
        "auto_successful_cells": auto["successful_cells"],
        "auto_errors": auto["errors"],
        "auto_engine_error": auto["engine_error"],
        "executed_cells": auto["successful_cells"],
        "errors": auto["errors"],
        "generated_files": generated,
        "score_parts": {
            "structure": check_score,
            "placeholders": placeholder_score,
            "execution": run_score,
            "runtime": error_score,
        },
    }


def _analyze_bundle(session: dict) -> dict:
    workspace: Path = session["workspace"]
    bundle_items = session.get("bundle_items", [])
    total_weight = int(session.get("bundle_total_weight") or sum(int(x.get("weight", 0)) for x in bundle_items) or 100)
    bundle_reports: list[dict] = []
    all_checks: list[dict] = []
    all_errors: list[dict] = []
    all_saved_errors: list[dict] = []
    all_generated: list[str] = []
    total_placeholders = 0
    total_code_cells = 0
    total_all_cells = 0
    total_saved_exec = 0
    total_auto_exec = 0
    total_auto_ok = 0
    weighted_sum = 0.0
    any_engine_err: list[str] = []

    for item in bundle_items:
        sub_session = {
            "workspace": workspace / item["subdir"],
            "notebook": item["notebook"],
            "qid": item["qid"],
            "initial_files": set(item.get("initial_files", [])),
        }
        rep = _analyze_notebook(sub_session)
        item_score = rep.get("score") or 0
        item_weighted = round(item_score * item["weight"] / 100.0, 2)
        weighted_sum += item_weighted
        prefix = f"[模块{item['code']} {item['qid']}] "
        for chk in rep.get("checks", []):
            tagged = dict(chk)
            tagged["label"] = prefix + str(chk.get("label", ""))
            tagged["module_code"] = item["code"]
            tagged["module_qid"] = item["qid"]
            all_checks.append(tagged)
        for err in rep.get("auto_errors", []):
            e = dict(err)
            e["module_code"] = item["code"]
            e["module_qid"] = item["qid"]
            all_errors.append(e)
        for err in rep.get("saved_errors", []):
            e = dict(err)
            e["module_code"] = item["code"]
            e["module_qid"] = item["qid"]
            all_saved_errors.append(e)
        for gen in rep.get("generated_files", []):
            all_generated.append(f"{item['subdir']}/{gen}")
        if rep.get("auto_engine_error"):
            any_engine_err.append(f"{item['code']}({item['qid']}): {rep['auto_engine_error']}")
        total_placeholders += int(rep.get("placeholders") or 0)
        total_code_cells += int(rep.get("code_cells") or 0)
        total_all_cells += int(rep.get("total_code_cells") or 0)
        total_saved_exec += int(rep.get("saved_executed_cells") or 0)
        total_auto_exec += int(rep.get("auto_executed_cells") or 0)
        total_auto_ok += int(rep.get("auto_successful_cells") or 0)
        bundle_reports.append({
            "code": item["code"],
            "name": item["name"],
            "qid": item["qid"],
            "weight": item["weight"],
            "subdir": item["subdir"],
            "notebook": item["notebook"],
            "score": rep.get("score"),
            "weighted_score": item_weighted,
            "placeholders": rep.get("placeholders", 0),
            "code_cells": rep.get("code_cells", 0),
            "auto_successful_cells": rep.get("auto_successful_cells", 0),
            "auto_errors": rep.get("auto_errors", []),
            "checks": rep.get("checks", []),
            "task_score_parts": rep.get("task_score_parts"),
            "score_parts": rep.get("score_parts"),
            "generated_files": rep.get("generated_files", []),
        })

    weighted_score = round(weighted_sum, 1)
    normalized_score = round(weighted_sum / total_weight * 100) if total_weight > 0 else 0
    if normalized_score == 100 and any(not x["ok"] for x in all_checks):
        normalized_score = 99
    score_note = (
        f"省赛连考自动初评（{session.get('mode_label', '')}）："
        f"按赛项模块权重加权得分 {weighted_score} / {total_weight}（折算百分制 {normalized_score} / 100）。"
        "模块 E 中的书面设计文档、架构说明与演示答辩仍需结合仪表盘自评表人工验收。"
    )
    return {
        "score": normalized_score,
        "bundle_weighted_score": weighted_score,
        "bundle_total_weight": total_weight,
        "bundle_reports": bundle_reports,
        "score_note": score_note,
        "score_status": "graded",
        "grading_version": 2,
        "task_score_parts": None,
        "generic_subtotal": None,
        "checks": all_checks,
        "placeholders": total_placeholders,
        "code_cells": total_code_cells,
        "total_code_cells": total_all_cells,
        "saved_executed_cells": total_saved_exec,
        "saved_errors": all_saved_errors,
        "auto_execution_available": True,
        "auto_executed_cells": total_auto_exec,
        "auto_successful_cells": total_auto_ok,
        "auto_errors": all_errors,
        "auto_engine_error": "；".join(any_engine_err),
        "executed_cells": total_auto_ok,
        "errors": all_errors,
        "generated_files": sorted(all_generated),
        "score_parts": {
            "structure": None,
            "placeholders": None,
            "execution": None,
            "runtime": None,
        },
    }


def _submit_exam(session_id: str) -> dict:
    global ACTIVE_SESSION, LAST_RESULT
    with LOCK:
        session = ACTIVE_SESSION
        if not session:
            raise ApiError(404, "当前没有正在进行的模拟考试")
        if session_id and session_id != session["id"]:
            raise ApiError(409, "提交的考试会话与当前会话不一致")

        report = _analyze_bundle(session) if session.get("bundle_items") else _analyze_notebook(session)
        submitted_at = _now_ms()
        report.update({
            "id": session["id"],
            "qid": session["qid"],
            "mode": session.get("mode", "single"),
            "mode_label": session.get("mode_label", ""),
            "closed_book": bool(session.get("closed_book", False)),
            "notebook": session["notebook"],
            "started_at_ms": session["started_at_ms"],
            "submitted_at_ms": submitted_at,
            "elapsed_seconds": max(0, int((submitted_at - session["started_at_ms"]) / 1000)),
            "duration_minutes": session["duration_minutes"],
        })

        session["submitted"] = True
        _stop_jupyter(session)
        workspace: Path = session["workspace"]
        (workspace / "score.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        HISTORY_ROOT.mkdir(parents=True, exist_ok=True)
        history_dir = HISTORY_ROOT / session["id"]
        suffix = 1
        while history_dir.exists():
            history_dir = HISTORY_ROOT / f"{session['id']}_{suffix}"
            suffix += 1
        if not workspace.resolve().is_relative_to(EXAM_ROOT.resolve()) or workspace.resolve() == EXAM_ROOT.resolve():
            raise ApiError(500, "答卷目录不在考试工作区内，未移动文件")
        if not history_dir.resolve().is_relative_to(HISTORY_ROOT.resolve()):
            raise ApiError(500, "归档目录无效，未移动文件")
        try:
            shutil.move(str(workspace), str(history_dir))
            report["history_dir"] = str(history_dir)
            if history_dir.name != report["id"]:
                report["original_session_id"] = report["id"]
                report["id"] = history_dir.name
        except Exception as exc:
            report["history_dir"] = str(workspace)
            report["history_warning"] = str(exc)

        final_score_path = Path(report["history_dir"]) / "score.json"
        try:
            final_score_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

        LAST_RESULT = report
        ACTIVE_SESSION = None
        return report


def _record_from_folder(folder: Path, status: str) -> dict | None:
    meta = _read_json(folder / "_exam_session.json")
    score = _read_json(folder / "score.json") if status == "submitted" else {}
    qid = str(meta.get("qid") or score.get("qid") or "").strip()
    if not qid:
        m = re.search(r"(\d+\.\d+\.\d+)", folder.name)
        qid = m.group(1) if m else "未知"
    mode = str(meta.get("mode") or score.get("mode") or "single")
    mode_label = str(meta.get("mode_label") or score.get("mode_label") or "")
    closed_book = bool(meta.get("closed_book") or score.get("closed_book"))
    bundle_items = meta.get("bundle_items") or []
    notebook_name = str(meta.get("notebook") or score.get("notebook") or f"{qid}.ipynb")
    notebook_path = folder / notebook_name
    has_nb = notebook_path.exists()
    if not has_nb and bundle_items:
        has_nb = any((folder / str(it.get("rel_notebook", ""))).exists() for it in bundle_items)
    bundle_reports = score.get("bundle_reports") or []
    return {
        "id": folder.name,
        "qid": qid,
        "mode": mode,
        "mode_label": mode_label,
        "closed_book": closed_book,
        "bundle_qids": [it.get("qid") for it in bundle_items if it.get("qid")],
        "bundle_weighted_score": score.get("bundle_weighted_score"),
        "bundle_total_weight": score.get("bundle_total_weight") or meta.get("bundle_total_weight"),
        "bundle_module_scores": [
            {"code": br.get("code"), "qid": br.get("qid"), "score": br.get("score"), "weight": br.get("weight")}
            for br in bundle_reports
        ],
        "status": status,
        "notebook": notebook_name,
        "started_at_ms": int(meta.get("started_at_ms") or score.get("started_at_ms") or int(folder.stat().st_mtime * 1000)),
        "deadline_ms": int(meta.get("deadline_ms") or 0),
        "duration_minutes": int(meta.get("duration_minutes") or score.get("duration_minutes") or 0),
        "submitted_at_ms": int(score.get("submitted_at_ms") or 0),
        "elapsed_seconds": int(score.get("elapsed_seconds") or 0),
        "score": score.get("score"),
        "has_notebook": has_nb,
        "folder": str(folder),
    }


def _list_exam_records() -> list[dict]:
    records: list[dict] = []
    active_id = None
    with LOCK:
        if ACTIVE_SESSION:
            active = _safe_session(ACTIVE_SESSION)
            if active:
                active_id = active["id"]
                records.append({
                    **active,
                    "status": "active",
                    "score": None,
                    "has_notebook": True,
                    "folder": active["workspace"],
                })

    if EXAM_ROOT.is_dir():
        for folder in EXAM_ROOT.iterdir():
            if folder.is_dir() and folder.name != active_id:
                item = _record_from_folder(folder, "unfinished")
                if item:
                    records.append(item)
    if HISTORY_ROOT.is_dir():
        for folder in HISTORY_ROOT.iterdir():
            if folder.is_dir():
                item = _record_from_folder(folder, "submitted")
                if item:
                    records.append(item)

    records.sort(key=lambda x: int(x.get("started_at_ms") or 0), reverse=True)
    return records


def _locate_record(record_id: str) -> tuple[Path, str]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", record_id or ""):
        raise ApiError(400, "记录编号格式不正确")
    with LOCK:
        if ACTIVE_SESSION and ACTIVE_SESSION.get("id") == record_id:
            return Path(ACTIVE_SESSION["workspace"]), "active"
    folder = EXAM_ROOT / record_id
    if folder.is_dir():
        return folder, "unfinished"
    folder = HISTORY_ROOT / record_id
    if folder.is_dir():
        return folder, "submitted"
    raise ApiError(404, "没有找到这条考试记录")


def _output_for_review(output: dict) -> dict:
    typ = output.get("output_type", "")
    if typ == "stream":
        text = output.get("text", "")
        if isinstance(text, list):
            text = "".join(text)
        return {"type": "stream", "text": str(text)}
    if typ == "error":
        tb = output.get("traceback", []) or []
        return {
            "type": "error",
            "ename": output.get("ename", "Error"),
            "evalue": output.get("evalue", ""),
            "text": "\n".join(str(x) for x in tb),
        }
    if typ in {"execute_result", "display_data"}:
        data = output.get("data", {}) or {}
        text = data.get("text/plain", "")
        if isinstance(text, list):
            text = "".join(text)
        result = {"type": typ, "text": str(text)}
        if "image/png" in data:
            result["image_png"] = data["image/png"]
        return result
    return {"type": typ, "text": ""}


def _extract_notebook_cells(notebook: dict, module_meta: dict | None = None) -> list[dict]:
    cells = []
    for index, cell in enumerate(notebook.get("cells", []), start=1):
        typ = cell.get("cell_type", "")
        if typ not in {"code", "markdown", "raw"}:
            continue
        item = {
            "index": index,
            "cell_type": typ,
            "source": _cell_source(cell),
            "execution_count": cell.get("execution_count"),
            "outputs": [],
        }
        if module_meta:
            item.update(module_meta)
        if typ == "code":
            item["outputs"] = [_output_for_review(o) for o in (cell.get("outputs", []) or [])]
        cells.append(item)
    return cells


def _get_exam_record(record_id: str) -> dict:
    folder, status = _locate_record(record_id)
    meta = _read_json(folder / "_exam_session.json")
    score = _read_json(folder / "score.json") if (folder / "score.json").exists() else {}
    qid = str(meta.get("qid") or score.get("qid") or "")
    notebook_name = str(meta.get("notebook") or score.get("notebook") or f"{qid}.ipynb")
    bundle_items = meta.get("bundle_items") or []

    if bundle_items:
        cells: list[dict] = []
        for item in bundle_items:
            rel_nb = str(item.get("rel_notebook") or f"{item.get('subdir', '')}/{item.get('notebook', '')}")
            nb_path = folder / rel_nb
            cells.append({
                "index": 0,
                "cell_type": "section",
                "source": f"模块 {item.get('code', '')} · {item.get('qid', '')}（{item.get('name', '')} · 权重 {item.get('weight', '')} 分）",
                "module_code": item.get("code", ""),
                "module_qid": item.get("qid", ""),
                "execution_count": None,
                "outputs": [],
            })
            if nb_path.exists():
                try:
                    nb = json.loads(nb_path.read_text(encoding="utf-8"))
                    cells.extend(_extract_notebook_cells(nb, {
                        "module_code": item.get("code", ""),
                        "module_qid": item.get("qid", ""),
                    }))
                except Exception as exc:
                    cells.append({
                        "index": 0,
                        "cell_type": "raw",
                        "source": f"无法读取模块 Notebook：{exc}",
                        "execution_count": None,
                        "outputs": [],
                    })
        return {
            "id": record_id,
            "qid": qid,
            "mode": str(meta.get("mode") or score.get("mode") or "bundle"),
            "mode_label": str(meta.get("mode_label") or score.get("mode_label") or ""),
            "closed_book": bool(meta.get("closed_book") or score.get("closed_book")),
            "bundle_items": [{k: v for k, v in it.items() if k != "initial_files"} for it in bundle_items],
            "status": status,
            "notebook": notebook_name,
            "meta": meta,
            "score": score,
            "cells": cells,
        }

    notebook_path = folder / notebook_name
    if not notebook_path.exists():
        candidates = sorted(folder.glob("*.ipynb"))
        if not candidates:
            raise ApiError(404, "这条记录中没有找到 Notebook")
        notebook_path = candidates[0]
        notebook_name = notebook_path.name

    try:
        notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ApiError(500, f"无法读取记录中的 Notebook：{exc}")

    return {
        "id": record_id,
        "qid": qid,
        "mode": str(meta.get("mode") or score.get("mode") or "single"),
        "mode_label": str(meta.get("mode_label") or score.get("mode_label") or ""),
        "closed_book": bool(meta.get("closed_book") or score.get("closed_book")),
        "bundle_items": [],
        "status": status,
        "notebook": notebook_name,
        "meta": meta,
        "score": score,
        "cells": _extract_notebook_cells(notebook),
    }


def _system_status() -> dict:
    return {
        "grading_version": 2,
        "grading_question_count": len(QUESTION_PROFILES),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "notebook_installed": importlib.util.find_spec("notebook") is not None,
        "nbformat_installed": importlib.util.find_spec("nbformat") is not None,
        "nbclient_installed": importlib.util.find_spec("nbclient") is not None,
        "jupyter_port": JUPYTER_PORT,
        "beginner_jupyter_port": BEGINNER_JUPYTER_PORT,
        "source_root_exists": SOURCE_ROOT.is_dir(),
        "bundle_modes": {
            k: {"label": v["label"], "duration_minutes": v["duration_minutes"], "total_weight": v["total_weight"]}
            for k, v in BUNDLE_PRESETS.items()
        },
    }


class PracticalHandler(SimpleHTTPRequestHandler):
    extensions_map = SimpleHTTPRequestHandler.extensions_map.copy()
    extensions_map.update({
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".md": "text/plain; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".csv": "text/csv; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
    })

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _send_json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            raise ApiError(400, "请求 JSON 格式不正确")

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path == "/api/beginner/jupyter/status":
                self._send_json(200, {"ok": True, **_beginner_jupyter_status()})
                return
            if path == "/api/beginner/grades":
                grades = {}
                if BEGINNER_GRADE_ROOT.is_dir():
                    for record in BEGINNER_GRADE_ROOT.glob("*.json"):
                        if not re.fullmatch(r"[A-E][1-6]", record.stem):
                            continue
                        data = _read_json(record)
                        if data.get("lesson_id") == record.stem and data.get("passed") is True:
                            grades[record.stem] = {
                                "passed": True, "checked_at": data.get("checked_at", "")
                            }
                self._send_json(200, {"ok": True, "grades": grades})
                return
            if path == "/api/answer":
                qid = (parse_qs(parsed.query).get("qid") or [""])[0]
                try:
                    answer = get_reference_answer(qid, ROOT)
                except ValueError as exc:
                    raise ApiError(400, str(exc)) from exc
                except FileNotFoundError as exc:
                    raise ApiError(404, "本题参考答案或配套 Notebook 尚未准备好") from exc
                self._send_json(200, {"ok": True, **answer})
                return
            if path == "/api/exam/question":
                qid = (parse_qs(parsed.query).get("qid") or [""])[0]
                if qid not in QUESTION_PROFILES:
                    raise ApiError(404, "没有找到题目")
                self._send_json(200, {"qid": qid, "duration_minutes": grading.duration_minutes(qid)})
                return
            if path == "/api/system/status":
                self._send_json(200, {"ok": True, "system": _system_status()})
                return
            if path == "/api/exam/status":
                with LOCK:
                    session = _safe_session(ACTIVE_SESSION)
                    last = LAST_RESULT
                self._send_json(200, {
                    "ok": True,
                    "active": bool(session),
                    "session": session,
                    "last_result": last,
                })
                return
            if path == "/api/exam/records":
                self._send_json(200, {"ok": True, "records": _list_exam_records()})
                return
            if path == "/api/exam/record":
                record_id = (parse_qs(parsed.query).get("id") or [""])[0]
                self._send_json(200, {"ok": True, "record": _get_exam_record(record_id)})
                return
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except ApiError as exc:
            self._send_json(exc.status, {"ok": False, "message": exc.message, **exc.extra})
        except Exception as exc:
            self._send_json(500, {"ok": False, "message": str(exc)})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            if path == "/api/exam/start":
                mode = str(body.get("mode", "single") or "single").strip().lower()
                qids = body.get("qids") if isinstance(body.get("qids"), list) else None
                closed_book = bool(body.get("closed_book", False))
                session = _start_exam(
                    str(body.get("qid", "")).strip(),
                    mode=mode,
                    qids=qids,
                    closed_book=closed_book,
                )
                self._send_json(200, {"ok": True, "session": session})
                return
            if path == "/api/exam/submit":
                report = _submit_exam(str(body.get("session_id", "")).strip())
                self._send_json(200, {"ok": True, "report": report})
                return
            if path == "/api/beginner/jupyter/start":
                info = _start_beginner_jupyter(str(body.get("path", "")).strip())
                self._send_json(200, {"ok": True, **info})
                return
            self._send_json(404, {"ok": False, "message": "未知 API"})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except ApiError as exc:
            self._send_json(exc.status, {"ok": False, "message": exc.message, **exc.extra})
        except Exception as exc:
            self._send_json(500, {"ok": False, "message": str(exc)})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 7000
    EXAM_ROOT.mkdir(parents=True, exist_ok=True)
    HISTORY_ROOT.mkdir(parents=True, exist_ok=True)

    server = ThreadingHTTPServer(("127.0.0.1", port), PracticalHandler)
    print(f"AI Trainer: http://127.0.0.1:{port}/practice.html")
    print(f"Jupyter Notebook exam port: {JUPYTER_PORT}")
    print(f"Python: {sys.executable}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with LOCK:
            _stop_jupyter(ACTIVE_SESSION)
            _stop_beginner_jupyter()
        server.server_close()
