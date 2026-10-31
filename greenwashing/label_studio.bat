REM On Windows (Command Prompt)
ECHO OFF
.venv-label_studio\Scripts\activate         & :: label studio requires Python 3.12
py -m pip install --upgrade pip label_studio
set USE_ENFORCE_CSRF_CHECKS=false
set LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true

REM CRITICAL: Swap out "." for the absolute path using escaped double backslashes
set LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT=C:\\Users\\ion\\git\\GreenwashingTriples\\greenwashing

set LABEL_STUDIO_BASE_DATA_DIR=C:\\Users\\ion\\git\\GreenwashingTriples\\greenwashing
label-studio start --data-dir .
