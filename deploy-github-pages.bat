@echo off
REM Requirements Tracker - GitHub Pages Deployment Script (Windows)
REM Copyright (C) 2024 DRYTRIX
REM
REM This program is free software: you can redistribute it and/or modify
REM it under the terms of the GNU General Public License as published by
REM the Free Software Foundation, either version 3 of the License, or
REM (at your option) any later version.
REM
REM This program is distributed in the hope that it will be useful,
REM but WITHOUT ANY WARRANTY; without even the implied warranty of
REM MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
REM GNU General Public License for more details.
REM
REM You should have received a copy of the GNU General Public License
REM along with this program.  If not, see <https://www.gnu.org/licenses/>.

echo 🚀 Requirements Tracker - GitHub Pages Deployment Script
echo ========================================================

REM Check if we're in the right directory
if not exist "app.py" (
    echo ❌ Error: This script must be run from the RequirementsTracker directory
    pause
    exit /b 1
)

if not exist "index.html" (
    echo ❌ Error: index.html not found. This script must be run from the RequirementsTracker directory
    pause
    exit /b 1
)

REM Check if git is available
git --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Git is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if we're in a git repository
if not exist ".git" (
    echo ❌ Error: This is not a git repository
    pause
    exit /b 1
)

echo 📋 Checking repository status...

REM Get current branch
for /f "tokens=*" %%i in ('git branch --show-current 2^>nul') do set CURRENT_BRANCH=%%i

if "%CURRENT_BRANCH%"=="" (
    echo ❌ Error: Could not determine current branch
    pause
    exit /b 1
)

echo    Current branch: %CURRENT_BRANCH%

REM Get remote URL
for /f "tokens=*" %%i in ('git remote get-url origin 2^>nul') do set REMOTE_URL=%%i
echo    Remote: %REMOTE_URL%

REM Check if remote is accessible
git ls-remote --exit-code origin >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Cannot access remote repository
    echo    Please check your internet connection and repository URL
    pause
    exit /b 1
)

echo ✅ Repository status OK

REM Check if required files exist
echo 📁 Checking required files...
set MISSING_FILES=

if not exist "index.html" set MISSING_FILES=!MISSING_FILES! index.html
if not exist "LICENSE" set MISSING_FILES=!MISSING_FILES! LICENSE
if not exist "README.md" set MISSING_FILES=!MISSING_FILES! README.md
if not exist ".nojekyll" set MISSING_FILES=!MISSING_FILES! .nojekyll
if not exist ".github\workflows\deploy.yml" set MISSING_FILES=!MISSING_FILES! .github\workflows\deploy.yml

if not "%MISSING_FILES%"=="" (
    echo ❌ Error: Missing required files: %MISSING_FILES%
    pause
    exit /b 1
)

echo ✅ All required files present

REM Check if screenshots exist
echo 🖼️  Checking screenshots...
if not exist "assets\screenshots" (
    echo ❌ Error: Screenshots directory not found: assets\screenshots
    pause
    exit /b 1
)

set MISSING_SCREENSHOTS=
if not exist "assets\screenshots\dashboard.png" set MISSING_SCREENSHOTS=!MISSING_SCREENSHOTS! dashboard.png
if not exist "assets\screenshots\projects.png" set MISSING_SCREENSHOTS=!MISSING_SCREENSHOTS! projects.png
if not exist "assets\screenshots\New Requirement.png" set MISSING_SCREENSHOTS=!MISSING_SCREENSHOTS! "New Requirement.png"
if not exist "assets\screenshots\Analytics.png" set MISSING_SCREENSHOTS=!MISSING_SCREENSHOTS! Analytics.png
if not exist "assets\screenshots\admin.png" set MISSING_SCREENSHOTS=!MISSING_SCREENSHOTS! admin.png

if not "%MISSING_SCREENSHOTS%"=="" (
    echo ⚠️  Warning: Missing screenshots: %MISSING_SCREENSHOTS%
    set /p CONTINUE="   Continue anyway? (y/N): "
    if /i not "%CONTINUE%"=="y" (
        echo ❌ Deployment cancelled
        pause
        exit /b 1
    )
) else (
    echo ✅ All screenshots present
)

REM Add all changes
echo 📝 Adding changes to git...
git add .

REM Check if there are changes to commit
git status --porcelain >nul 2>&1
if errorlevel 1 (
    echo ℹ️  No changes to commit
) else (
    echo 💾 Committing changes...
    git commit -m "Add GPL 3 license, update README with screenshots, and create GitHub Pages site

- Add GNU General Public License v3.0
- Update README.md with screenshots and improved documentation
- Create static GitHub Pages site (index.html)
- Add GitHub Actions workflow for automatic deployment
- Add .nojekyll file for custom static site
- Update license headers in main application files
- Create deployment documentation and scripts"
)

REM Push to GitHub
echo 🚀 Pushing to GitHub...
git push origin main

echo.
echo ✅ Deployment initiated successfully!
echo.
echo 📋 Next steps:
echo    1. Go to your repository on GitHub: https://github.com/DRYTRIX/RequirementsTracker
echo    2. Click on 'Settings' tab
echo    3. Scroll down to 'Pages' section
echo    4. Under 'Source', select 'Deploy from a branch'
echo    5. Choose 'gh-pages' branch
echo    6. Click 'Save'
echo.
echo    7. Go to 'Actions' tab to monitor deployment progress
echo    8. Once complete, your site will be available at:
echo       https://drytrix.github.io/RequirementsTracker/
echo.
echo 📚 For more information, see: setup-github-pages.md
echo.
echo 🎉 Happy coding!
pause
