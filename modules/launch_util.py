# Standard library imports for system operations and package management
import os
import importlib
import importlib.util
import shutil
import subprocess
import sys
import re
import logging
import importlib.metadata
import packaging.version
from packaging.requirements import Requirement

# Configure logging - suppress unnecessary warning messages
logging.getLogger("torch.distributed.nn").setLevel(logging.ERROR)
logging.getLogger("xformers").addFilter(lambda record: 'A matching Triton is not available' not in record.getMessage())

# Regular expression for parsing package requirements (e.g., "package==1.0.0")
re_requirement = re.compile(r"\s*([-\w]+)\s*(?:==\s*([-+.\w]+))?\s*")

# System configuration variables
python = sys.executable
default_command_live = (os.environ.get('LAUNCH_LIVE_OUTPUT') == "1")
index_url = os.environ.get('INDEX_URL', "")

# Set up path variables for module locations
modules_path = os.path.dirname(os.path.realpath(__file__))
script_path = os.path.dirname(modules_path)


def is_installed(package):
    """
    Check if a Python package is installed in the environment
    
    Args:
        package (str): Name of the package to check
    
    Returns:
        bool: True if package is installed, False otherwise
    """
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError:
        return False

    return spec is not None


def run(command, desc=None, errdesc=None, custom_env=None, live: bool = default_command_live) -> str:
    """
    Execute a shell command with error handling and output management
    
    Args:
        command (str): Command to execute
        desc (str, optional): Description of the command for logging
        errdesc (str, optional): Error description if command fails
        custom_env (dict, optional): Custom environment variables
        live (bool): Whether to show live output
    
    Returns:
        str: Command output
        
    Raises:
        RuntimeError: If command execution fails
    """
    if desc is not None:
        print(desc)

    run_kwargs = {
        "args": command,
        "shell": True,
        "env": os.environ if custom_env is None else custom_env,
        "encoding": 'utf8',
        "errors": 'ignore',
    }

    if not live:
        run_kwargs["stdout"] = run_kwargs["stderr"] = subprocess.PIPE

    result = subprocess.run(**run_kwargs)

    # Handle command execution errors
    if result.returncode != 0:
        error_bits = [
            f"{errdesc or 'Error running command'}.",
            f"Command: {command}",
            f"Error code: {result.returncode}",
        ]
        if result.stdout:
            error_bits.append(f"stdout: {result.stdout}")
        if result.stderr:
            error_bits.append(f"stderr: {result.stderr}")
        raise RuntimeError("\n".join(error_bits))

    return (result.stdout or "")


def run_pip(command, desc=None, live=default_command_live):
    """
    Execute a pip command with proper configuration
    
    Args:
        command (str): Pip command to execute
        desc (str, optional): Description of the installation
        live (bool): Whether to show live output
    
    Returns:
        str: Command output or None if failed
    """
    try:
        index_url_line = f' --index-url {index_url}' if index_url != '' else ''
        return run(f'"{python}" -m pip {command} --prefer-binary{index_url_line}', 
                  desc=f"Installing {desc}",
                  errdesc=f"Couldn't install {desc}", 
                  live=live)
    except Exception as e:
        print(e)
        print(f'CMD Failed {desc}: {command}')
        return None


def requirements_met(requirements_file):
    """
    Check if all requirements in a requirements file are satisfied
    
    Args:
        requirements_file (str): Path to requirements.txt file
    
    Returns:
        bool: True if all requirements are met, False otherwise
    """
    with open(requirements_file, "r", encoding="utf8") as file:
        for line in file:
            line = line.strip()
            if line == "" or line.startswith('#'):
                continue

            requirement = Requirement(line)
            package = requirement.name

            try:
                # Get installed version and check against requirement
                version_installed = importlib.metadata.version(package)
                installed_version = packaging.version.parse(version_installed)

                if installed_version not in requirement.specifier:
                    print(f"Version mismatch for {package}: Installed version {version_installed} does not meet requirement {requirement}")
                    return False
            except Exception as e:
                print(f"Error checking version for {package}: {e}")
                return False

    return True


def delete_folder_content(folder, prefix=None):
    """
    Delete all contents of a folder
    
    Args:
        folder (str): Path to folder to clean
        prefix (str, optional): Prefix for error messages
    
    Returns:
        bool: True if all deletions successful, False if any failed
    """
    result = True

    for filename in os.listdir(folder):
        file_path = os.path.join(folder, filename)
        try:
            # Remove files and symbolic links
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            # Remove directories
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print(f'{prefix}Failed to delete {file_path}. Reason: {e}')
            result = False

    return result