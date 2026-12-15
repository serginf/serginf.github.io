# serginf.github.io

Personal academic site of Sergi Nadal. Plain Jekyll, built by GitHub Pages on every push to `master`. No theme, no build step, no JavaScript dependencies.

## Where things are

Almost every change is an edit to one file in `_data/`. The pages only lay out what those files contain.

| To change | Edit |
| --- | --- |
| Name, role, intro paragraphs, profile links, office | `_data/profile.yml` |
| Publications (all of them, and which ones show on the home page) | `_data/publications.yml` |
| The Aran card on the home page | `_data/featured.yml` |
| Research lines (home page and the topics on "join us") | `_data/research.yml` |
| Software and funded projects | `_data/projects.yml` |
| PhD students, current and graduated | `_data/students.yml` |
| Bachelor's and master's theses supervised (the /theses/ page) | `_data/theses.yml` |
| Teaching | `_data/teaching.yml` |
| Current roles (service) | `_data/service.yml` |
| Awards | `_data/awards.yml` |
| The "join us" page: intro and group areas | `_data/join.yml` |

Each data file starts with a comment that explains its fields.

The rest:

- `_includes/pages/`: the body of each page, shared by both languages.
- `index.html`, `publications.html`, `join.html`, `theses.html` (English) and the same names under `ca/` (Catalan): short stubs that set the address, title and description and include the body.
- `_data/i18n.yml`: interface text in each language (menu, headings, buttons, dates) and the address of each page in each language.
- `_layouts/default.html`, `_includes/`: page frame, navigation and small shared pieces.
- `assets/css/site.css`: all styling. Colours for the light and dark themes are the variables at the top.
- `assets/js/site.js`: theme switch, email reveal, publication search. The site reads fine without it.
- `files/`: PDFs to serve from the site (empty now). `images/sergi.jpg`: the photo.
- `assets/social-card.png`: the image shown when a link to the site is shared (1200×630). Regenerate it if your role changes.

## Two languages

English is the default, at `/`. Catalan is at `/ca/`: `/ca/publicacions/`, `/ca/treballa-amb-nosaltres/`, `/ca/tesis/`. The EN · CA switch in the menu goes to the same page in the other language.

Content is written once, in English, in `_data/`. For the Catalan text, add the same field with `_ca` after its name, next to the English one:

```yaml
- name: Data discovery
  name_ca: Descobriment de dades
```

A field with no `_ca` version shows the English text on the Catalan pages, which is right for paper titles, names and venues. Publications and thesis titles are not translated.

To add a new page in both languages, put its body in `_includes/pages/`, add a stub in each language with the same `ref:` in the front matter, and add its address under `urls:` for each language in `_data/i18n.yml`.

## Add a paper

Add an entry at the top of its year in `_data/publications.yml`:

```yaml
- year: 2027
  type: conference        # journal | conference | workshop | preprint | chapter
  title: "Title of the Paper"
  authors: "A. Author, S. Nadal, B. Author"
  venue: "EDBT 2027"
  url: https://doi.org/...
  pdf: /files/2027-EDBT.pdf   # optional
  selected: true              # optional, also shows it on the home page
```

Or let the script fetch what is new on DBLP:

```sh
python3 scripts/update_publications.py --dry-run   # show what would be added
python3 scripts/update_publications.py             # add it
```

The script only adds entries and never touches existing ones. Check the type of what it adds, because DBLP does not tell workshops, demos and short papers apart. If DBLP answers with a browser check, save `https://dblp.org/pid/160/1064.xml` from a browser and pass it with `--file`. Papers that are not on DBLP are added by hand.

When a preprint gets published, edit its entry (type, venue, url) rather than adding a second one.

## Preview on your computer

```sh
bundle install
bundle exec jekyll serve
```

Then open <http://localhost:4000>. This needs Ruby and Bundler. It is optional: you can also edit on GitHub and let Pages build.

## Two rules the site follows

- **No CV.** There is no CV page or file, and nothing links to one. Do not put a CV in `files/`: everything in that folder is public and listed in the sitemap.
- **No email address in the page source.** The address is split into `email_user` and `email_domain` in `_data/profile.yml` and put together in the browser only when a visitor clicks "contact". Always show it with `{% include email.html %}`, never as plain text or a `mailto:` link.

## Old addresses

`/about/`, `/teaching/`, `/service/` and `/projects/` redirect to the home page (see `redirect_from` in `index.html`). `/publications/` is still the publications page.

## Credits

Typeface: IBM Plex Sans and IBM Plex Mono, SIL Open Font License (see `assets/fonts/LICENSE.txt`).
