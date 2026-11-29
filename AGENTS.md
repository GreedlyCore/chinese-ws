# Anki requests

For adding cards or creating subdecks, read `anki-helper/prompt-to-anki-txt.md`
and reuse `python3 -m anki_helper create` from `anki-helper/`. See that folder's
README for the input format. Save requested content under `anki-helper/data/`;
use a fresh bundle for a new request and reuse its bundle to resume an interrupted
apply. Use the existing renderer, duplicate checks, backup and verification
pipeline instead of writing a one-off creation script. Check examples against
current vocabulary and follow the prompt's proper-name rules.

For radical cards, use `anki-helper/prompt-to-radicals-anki-txt.md` instead.
Use `anki_helper.radicals.render` for its compact three-line answer and the
existing export/edit/apply workflow to preserve existing notes and review history.

# Handbook versions and source material

Keep source/reference folders such as `chinese-handbook/sources/` local and out
of Git commits. They are not needed for the website or PDF build.

The shared handbook release version lives in `chinese-handbook/version.tex` and
appears on both the PDF title page and the website. Version numbers and Git tags
use `chapter.solved`: the first number is the latest written chapter, and the
second counts handbook issues fixed and closed since that chapter became current.
Version `6.0` is the starting baseline with zero counted fixes. Count each
issue once when its fix is included in a release. For a newly written chapter,
use its number and reset the fix count to zero. Update the version file, commit
the release changes, and create and push an annotated tag with the exact version.
Issue closure alone does not automatically create a version or tag.
