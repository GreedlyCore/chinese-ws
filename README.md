# Chinese workspace

Tools and study materials for learning Chinese.

- **[Anki helper](anki-helper/README.md)** — export, edit, validate, and sync Anki cards; generate Mandarin audio.
- **[Hanzi graph](hanzi-graph/README.md)** — explore connections between characters and words in a saved Anki snapshot. Open `hanzi-graph/dist/index.html` or the portable `Hanzi-Words.html` locally.
- **[Chinese handbook](chinese-handbook/README.md)** — Chinese pronunciation and grammar notes, written in LaTeX.

Each folder has its own setup and usage instructions. Local Anki exports, environments, and handbook build output are excluded from Git.

## Website

The [Pages workflow](.github/workflows/pages.yml) publishes `hanzi-graph/dist/` when website files are pushed to `main`. In the GitHub repository, select **Settings → Pages → Source → GitHub Actions**. You can also deploy manually from the Actions tab.

The remote repository and live URL are not configured yet. For a repository named `chinese-workspace`, the graph URL will be `https://<username>.github.io/chinese-workspace/`. Replace this placeholder with the published link after the first successful deployment.
