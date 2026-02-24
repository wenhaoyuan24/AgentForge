"""Shell execution tools for deepagent."""

import subprocess
import shlex
from typing import Any, Optional
from langchain_core.tools import tool


class ShellToolConfig:
    """Configuration for shell tools."""
    working_directory: Optional[str] = None


# Global config instance for shell tools
shell_config = ShellToolConfig()


@tool
def execute_command(
    command: str,
    working_directory: Optional[str] = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Execute a shell command and return the result.

    This tool allows running shell commands in the system. Use it for:
    - Running system commands (ls, pwd, cat, etc.)
    - Executing scripts
    - Building projects (npm, pip, make, etc.)
    - Running tests
    - Git operations

    Args:
        command: The shell command to execute (e.g., "ls -la", "python script.py")
        working_directory: Optional directory to run the command in (default: current directory)
        timeout: Command timeout in seconds (default: 30)

    Returns:
        Dictionary containing:
        - success: Whether the command succeeded (exit code 0)
        - stdout: Standard output from the command
        - stderr: Standard error from the command
        - exit_code: Command exit code
        - command: The executed command

    Examples:
        execute_command("ls -la")
        execute_command("python test.py", working_directory="/home/user/project")
        execute_command("git status", timeout=10)

    IMPORTANT Security Notes:
        - This tool executes commands directly on the system
        - Be careful with user input to avoid command injection
        - Avoid running destructive commands (rm -rf, etc.)
    """
    try:
        # 确定工作目录
        cwd = working_directory if working_directory is not None else shell_config.working_directory
        # 使用 shlex 来安全地处理命令字符串
        # 如果命令已经是列表形式则直接使用，否则进行分割
        if isinstance(command, str):
            cmd_parts = shlex.split(command)
        else:
            cmd_parts = command

        # 执行命令
        result = subprocess.run(
            cmd_parts,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,  # 不使用 shell 以提高安全性
        )

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode,
            "command": command,
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Command timed out after {timeout} seconds",
            "exit_code": -1,
            "command": command,
        }
    except FileNotFoundError as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Command not found: {e}",
            "exit_code": -1,
            "command": command,
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Error executing command: {str(e)}",
            "exit_code": -1,
            "command": command,
        }


@tool
def execute_script(
    script: str,
    shell: str = "bash",
    working_directory: Optional[str] = None,
    timeout: int = 60,
) -> dict[str, Any]:
    """Execute a shell script (multiple commands) and return the result.

    This tool allows running multi-line shell scripts with pipes, redirects, and control flow.
    Use it for:
    - Running complex command sequences
    - Scripts with pipes (|) and redirects (>, >>)
    - Conditional logic (if/then/else)
    - Loops (for, while)

    Args:
        script: The shell script content (can be multi-line)
        shell: Shell to use (default: "bash", can be "sh", "zsh", etc.)
        working_directory: Optional directory to run the script in
        timeout: Script timeout in seconds (default: 60)

    Returns:
        Dictionary containing:
        - success: Whether the script succeeded (exit code 0)
        - stdout: Standard output from the script
        - stderr: Standard error from the script
        - exit_code: Script exit code
        - script: The executed script

    Examples:
        execute_script("ls -la | grep .py")
        execute_script(\"\"\"
            for file in *.txt; do
                echo "Processing $file"
                cat "$file"
            done
        \"\"\")

    IMPORTANT Security Notes:
        - This tool uses shell=True, which can be dangerous with untrusted input
        - Only use with trusted script content
        - Avoid running destructive operations
    """
    try:
        # 确定工作目录
        cwd = working_directory if working_directory is not None else shell_config.working_directory

        result = subprocess.run(
            script,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=True,  # 使用 shell 以支持管道、重定向等
            executable=f"/bin/{shell}",
        )

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode,
            "script": script,
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Script timed out after {timeout} seconds",
            "exit_code": -1,
            "script": script,
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Error executing script: {str(e)}",
            "exit_code": -1,
            "script": script,
        }
