@echo off
REM ============================================================================
REM Fms247 - continuar push depois que primeiro-push.bat falhou no git config
REM
REM Uso: coloca este .bat na mesma pasta onde rodou o primeiro-push.bat
REM      e executa com duplo clique.
REM ============================================================================

setlocal EnableExtensions

set "GITHUB_USER=guilherme-bz"
set "REPO_NAME=Fms247"
set "VERSION=v1.1.14"

echo.
echo === Fms247 - continuar push ===
echo.

if not exist ".git\" (
  echo [ERRO] Pasta .git nao encontrada aqui. Este .bat deve rodar na
  echo        mesma pasta onde voce rodou o primeiro-push.bat.
  pause
  exit /b 1
)

REM ---- Config do Git (so 1 vez na vida desta maquina Windows) ----
echo Vou configurar seu nome e email no Git globalmente ^(so 1 vez por maquina^).
echo Esses dados ficam gravados em CADA commit que voce fizer, publicamente.
echo.
echo.
echo 1^) Nome que vai aparecer nos commits
echo    Ex: Guilherme Bz, ou seu nome completo
echo.
set /p "GIT_NAME=Nome: "

echo.
echo 2^) Email para os commits
echo    DICA DE PRIVACIDADE: Se nao quiser expor seu email de verdade,
echo    use o proxy do GitHub:
echo        ID+USUARIO@users.noreply.github.com
echo    Pega seu ID em: https://github.com/settings/emails
echo    (secao "Keep my email addresses private" - tem um numero tipo 12345678)
echo    Fica algo como: 12345678+guilherme-bz@users.noreply.github.com
echo.
echo    Se usar seu email real, ele fica visivel em todos os commits publicos.
echo.
set /p "GIT_EMAIL=Email: "

if "%GIT_NAME%"=="" (
  echo [ERRO] Nome vazio.
  pause
  exit /b 1
)
if "%GIT_EMAIL%"=="" (
  echo [ERRO] Email vazio.
  pause
  exit /b 1
)

echo.
echo Configurando git...
git config --global user.name "%GIT_NAME%"
git config --global user.email "%GIT_EMAIL%"

echo.
echo [1/4] commit inicial...
git commit -q -m "Fms247 %VERSION% - first public release" -m "Standalone Windows monitoring tool com installer (Python bundled, NSSM service, i18n PT/EN/ES, autodiscovery UDP, logo oficial, atalhos Desktop+Start Menu)."
if errorlevel 1 goto :fail

echo [2/4] configurando remote origin...
git remote remove origin 2>nul
git remote add origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
if errorlevel 1 goto :fail

echo.
echo [3/4] push do main...
echo.
echo IMPORTANTE: quando perguntarem Password, cola o TOKEN (ghp_...),
echo             NAO a senha da sua conta GitHub.
echo             Username = %GITHUB_USER%
echo.
git push -u origin main
if errorlevel 1 goto :fail

echo.
echo [4/4] criando tag %VERSION% e fazendo push (dispara GitHub Actions)...
git tag -a %VERSION% -m "Release %VERSION%"
git push origin %VERSION%
if errorlevel 1 goto :fail

echo.
echo ============================================================================
echo  PRONTO!
echo ============================================================================
echo.
echo  Codigo publicado:
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%
echo.
echo  Releases ^(installers aparecem em 5-10 min^):
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%/releases
echo.
echo  Acompanha o build:
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%/actions
echo.
pause
exit /b 0

:fail
echo.
echo ============================================================================
echo  ERRO na etapa acima.
echo ============================================================================
echo.
echo  Se o erro foi autenticacao:
echo    - Username correto: %GITHUB_USER%
echo    - Password deve ser o TOKEN ^(ghp_...^), nao a senha
echo    - Se cancelou por engano, roda o .bat de novo
echo.
echo  Se foi "remote origin already exists": o .bat ja limpa isso,
echo    mas se persistir, roda:
echo      git remote remove origin
echo    e tenta de novo.
echo.
pause
exit /b 1
