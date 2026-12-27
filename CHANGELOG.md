# Changelog

All notable changes to the Requirements Tracker project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] - 2024-01-XX

### Added
- **GNU General Public License v3.0**: Added full GPL 3 license to the project
- **GitHub Pages Static Site**: Created a modern, responsive landing page (`index.html`)
- **GitHub Actions Workflow**: Automated deployment to GitHub Pages (`.github/workflows/deploy.yml`)
- **Enhanced README**: Updated with screenshots, badges, and improved documentation
- **Deployment Scripts**: Added deployment automation scripts for both Linux/macOS and Windows
- **License Headers**: Added GPL 3 license headers to main application files
- **Documentation**: Created comprehensive setup guides and deployment documentation

### Changed
- **License**: Changed from "internal use only" to GNU General Public License v3.0
- **README.md**: Completely redesigned with:
  - Screenshots from assets folder
  - Modern badges and icons
  - Improved structure and formatting
  - Better navigation and links
  - Contributing guidelines
- **Documentation**: Enhanced with clear setup instructions and troubleshooting guides

### Technical Details

#### Files Added
- `LICENSE` - Full GNU General Public License v3.0 text
- `index.html` - Static GitHub Pages landing site
- `.nojekyll` - Disable Jekyll processing for custom static site
- `.github/workflows/deploy.yml` - GitHub Actions deployment workflow
- `setup-github-pages.md` - Comprehensive setup guide
- `deploy-github-pages.sh` - Linux/macOS deployment script
- `deploy-github-pages.bat` - Windows deployment script
- `CHANGELOG.md` - This changelog file

#### Files Modified
- `README.md` - Complete redesign with screenshots and improved documentation
- `app.py` - Added GPL 3 license header
- `run.py` - Added GPL 3 license header

#### Features of the GitHub Pages Site
- **Modern Design**: Bootstrap 5.3 with custom CSS
- **Responsive Layout**: Works on desktop, tablet, and mobile
- **Interactive Elements**: Smooth scrolling, hover effects, animations
- **SEO Optimized**: Meta tags, Open Graph, Twitter Cards
- **Screenshots Integration**: Displays all application screenshots
- **Proper Links**: All links point to correct GitHub repository URLs
- **Accessibility**: Semantic HTML and ARIA labels

#### GitHub Actions Workflow
- **Automatic Deployment**: Triggers on push to main branch
- **gh-pages Branch**: Creates and maintains deployment branch
- **No Jekyll**: Uses custom static site without Jekyll processing
- **Error Handling**: Proper error checking and validation

### Repository Structure
```
RequirementsTracker/
├── LICENSE                    # GPL 3 license
├── README.md                  # Enhanced documentation with screenshots
├── index.html                 # GitHub Pages landing site
├── .nojekyll                  # Disable Jekyll processing
├── .github/
│   └── workflows/
│       └── deploy.yml         # GitHub Actions deployment
├── assets/
│   └── screenshots/           # Application screenshots
├── setup-github-pages.md      # Setup guide
├── deploy-github-pages.sh     # Linux/macOS deployment script
├── deploy-github-pages.bat    # Windows deployment script
├── CHANGELOG.md               # This changelog
└── ... (existing project files)
```

### Next Steps
1. **Enable GitHub Pages**: Follow the setup guide to enable GitHub Pages in repository settings
2. **Monitor Deployment**: Check the Actions tab for deployment progress
3. **Verify Site**: Once deployed, verify the site at `https://drytrix.github.io/RequirementsTracker/`
4. **Custom Domain** (Optional): Configure custom domain if desired

### Links
- **Live Site**: https://drytrix.github.io/RequirementsTracker/
- **Repository**: https://github.com/DRYTRIX/RequirementsTracker
- **Setup Guide**: [setup-github-pages.md](setup-github-pages.md)
- **License**: [LICENSE](LICENSE)

---

## License

This changelog is part of the Requirements Tracker project and is licensed under the GNU General Public License v3.0.
