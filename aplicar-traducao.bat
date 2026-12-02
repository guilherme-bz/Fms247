@echo off
REM ============================================================================
REM Fms247 - Apply English translation to the repo
REM ============================================================================
setlocal EnableExtensions

echo.
echo === Fms247 - Apply English translation ===
echo.

REM --- Sanity checks (using goto, no inline if-parens trap) ---
if not exist ".git\" goto :not_a_repo
if not exist "README.md" goto :no_readme

where git >nul 2>&1
if errorlevel 1 goto :no_git

if not exist "fms247-en-translation.zip" goto :no_zip

echo [1/6] git pull - fetching latest changes from GitHub...
git pull origin main
if errorlevel 1 goto :pull_failed

echo.
echo [2/6] Deleting obsolete files...
if exist "COMO-PUBLICAR.md" git rm -f COMO-PUBLICAR.md
if exist "primeiro-push.bat" git rm -f primeiro-push.bat
if exist "continuar-push.bat" git rm -f continuar-push.bat

echo.
echo [3/6] Extracting translation zip over the repo...
powershell -NoProfile -Command "Expand-Archive -Path 'fms247-en-translation.zip' -DestinationPath '.' -Force"
if errorlevel 1 goto :extract_failed

echo.
echo [4/6] Staging all changes...
git add -A

echo.
echo [5/6] Review changes before commit:
git status
echo.
echo         Press Ctrl+C to abort, or any key to commit + push.
pause

echo.
echo [6/6] Committing and pushing...
git commit -m "docs: translate project documents to English"
if errorlevel 1 goto :commit_failed

git push origin main
if errorlevel 1 goto :push_failed

echo.
echo ============================================================================
echo  DONE! Translation applied.
echo ============================================================================
echo.
echo  Check your repo:
echo    https://github.com/guilherme-bz/Fms247
echo.
echo  English README now at the top. Portuguese version available at:
echo    https://github.com/guilherme-bz/Fms247/blob/main/README.pt-BR.md
echo.
pause
exit /b 0

:not_a_repo
echo [ERROR] This is not a git repo. Copy this .bat into your local Fms247
echo         folder - the same folder as README.md, .git, server, agent.
pause
exit /b 1

:no_readme
echo [ERROR] README.md not found. Are you in the right folder?
pause
exit /b 1

:no_git
echo [ERROR] git not found in PATH.
pause
exit /b 1

:no_zip
echo [ERROR] fms247-en-translation.zip not found in this folder.
echo         Download it from the chat and place it here first.
pause
exit /b 1

:pull_failed
echo [ERROR] git pull failed. Fix any conflicts manually, then re-run.
pause
exit /b 1

:extract_failed
echo [ERROR] Failed to extract zip.
pause
exit /b 1

:commit_failed
echo [ERROR] git commit failed. Check the message above.
pause
exit /b 1

:push_failed
echo [ERROR] git push failed. Check the message above.
echo         You can retry manually with: git push origin main
pause
exit /b 1
