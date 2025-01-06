import os

# Define root directory and path to embedded Python
win32_root = os.path.dirname(os.path.dirname(__file__))
python_embeded_path = os.path.join(win32_root, 'python_embeded')

# Check if this is a standalone Windows build by verifying python_embeded directory exists
is_win32_standalone_build = os.path.exists(python_embeded_path) and os.path.isdir(python_embeded_path)

# Template for the batch file command
win32_cmd = '''
.\python_embeded\python.exe -s Fooocus\entry_with_update.py {cmds} %*
pause
'''

def build_launcher():
    # Only proceed if this is a standalone Windows build
    if not is_win32_standalone_build:
        return

    # Create launchers for different presets (None, 'anime', 'realistic')
    presets = [None, 'anime', 'realistic']

    for preset in presets:
        # Replace {cmds} placeholder with preset parameter if one is specified
        win32_cmd_preset = win32_cmd.replace('{cmds}', '' if preset is None else f'--preset {preset}')
        # Generate appropriate batch file name based on preset
        bat_path = os.path.join(win32_root, 'run.bat' if preset is None else f'run_{preset}.bat')
        # Create batch file if it doesn't already exist
        if not os.path.exists(bat_path):
            with open(bat_path, "w", encoding="utf-8") as f:
                f.write(win32_cmd_preset)
    return
