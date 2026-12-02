@echo off
REM ============================================================================
REM Fms247 - primeiro push pro GitHub
REM ============================================================================
REM
REM Uso:
REM   1. Extrai fms247-v1.1.14.zip numa pasta (ex: C:\dev\Fms247)
REM   2. Copia este .bat pra dentro dessa pasta (ao lado de README.md)
REM   3. Edita a linha GITHUB_USER abaixo com seu usuario do GitHub
REM   4. Executa o .bat (duplo clique ou no cmd)
REM
REM O que faz:
REM   - git init + branch main
REM   - git add . + commit "Fms247 v1.1.14"
REM   - git remote add origin https://github.com/USUARIO/Fms247.git
REM   - git push -u origin main
REM   - cria tag v1.1.14 e faz push dela (dispara GitHub Actions)
REM ============================================================================

setlocal EnableExtensions EnableDelayedExpansion

REM ======== EDITA AQUI ========
set "GITHUB_USER=guilherme-bz"
set "REPO_NAME=Fms247"
set "VERSION=v1.1.14"
REM ============================

echo.
echo === Fms247 - primeiro push pro GitHub ===
echo.
echo Usuario:  %GITHUB_USER%
echo Repo:     %REPO_NAME%
echo Versao:   %VERSION%
echo.

if "%GITHUB_USER%"=="SEU_USUARIO_AQUI" (
  echo [ERRO] Voce precisa editar a linha GITHUB_USER deste .bat antes.
  echo        Abre com Bloco de Notas e troca SEU_USUARIO_AQUI pelo seu
  echo        usuario do GitHub.
  pause
  exit /b 1
)

where git >nul 2>&1
if errorlevel 1 (
  echo [ERRO] Git nao encontrado. Instala em https://git-scm.com/download/win
  pause
  exit /b 1
)

if not exist "README.md" (
  echo [ERRO] Este .bat tem que rodar dentro da pasta extraida do zip
  echo        ^(mesma pasta que README.md, server\, agent\^).
  pause
  exit /b 1
)

if exist ".git\" (
  echo [AVISO] Ja existe pasta .git aqui. Esse script e pra primeiro push.
  echo         Se voce ja tem repo configurado, usa git normal.
  pause
  exit /b 1
)

echo [1/6] git init...
git init -q
if errorlevel 1 goto :fail

echo [2/6] renomeando branch pra main...
git branch -M main

echo [3/6] git add . (pode demorar uns segundos)...
git add .
if errorlevel 1 goto :fail

echo [4/6] commit inicial...
git commit -q -m "Fms247 %VERSION% - first public release" -m "Standalone Windows monitoring tool com installer (Python bundled, NSSM service, i18n PT/EN/ES, autodiscovery UDP, logo oficial, atalhos Desktop+Start Menu)."
if errorlevel 1 goto :fail

echo [5/6] configurando remote origin...
git remote add origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
if errorlevel 1 goto :fail

echo [5.5] push do main (vai pedir usuario/token do GitHub)...
echo.
echo IMPORTANTE: na proxima tela, usa seu USERNAME do GitHub e um
echo             PERSONAL ACCESS TOKEN como senha (nao a senha normal).
echo             Gera o token em: https://github.com/settings/tokens
echo             Escopo necessario: repo (todo)
echo.
git push -u origin main
if errorlevel 1 goto :fail

echo [6/6] criando tag %VERSION% e fazendo push (dispara GitHub Actions)...
git tag -a %VERSION% -m "Release %VERSION%"
git push origin %VERSION%
if errorlevel 1 goto :fail

echo.
echo ============================================================================
echo  PRONTO!
echo ============================================================================
echo.
echo  Codigo publicado em:
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%
echo.
echo  GitHub Actions ja comecou a buildar os 2 installers.
echo  Em 5-10 min a Release %VERSION% vai aparecer aqui com os .exe anexados:
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%/releases
echo.
echo  Acompanha o build em:
echo    https://github.com/%GITHUB_USER%/%REPO_NAME%/actions
echo.
pause
exit /b 0

:fail
echo.
echo ============================================================================
echo  ERRO na etapa acima. Script interrompido.
echo ============================================================================
echo.
echo  Dicas comuns:
echo    - Autenticacao: use Personal Access Token como senha
echo      ^(https://github.com/settings/tokens, escopo "repo"^)
echo    - Repo nao existe no GitHub ainda: crie em github.com/new primeiro
echo    - Nome errado: confere se GITHUB_USER e REPO_NAME batem com o que
echo      voce criou no GitHub
echo.
pause
exit /b 1
