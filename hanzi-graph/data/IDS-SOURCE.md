# Character decomposition source

`ids.txt` is a snapshot downloaded on 2026-11-19 from:
https://raw.githubusercontent.com/cjkvi/cjkvi-ids/master/ids.txt

Copyright (c) 2014–2017 CJKVI Database. Based on CHISE IDS Database.
Upstream terms: https://github.com/cjkvi/cjkvi-ids#licenses
GPLv2 text is preserved in `../dist/IDS-LICENSE.txt` and embedded in the portable page.
The unmodified input is retained here, including its copyright header, for reproducible offline builds.

We prefer an explicitly G-tagged mainland decomposition where present, otherwise
use the first listed form. Region annotations are removed before parsing. Invalid
or entity-based decompositions are unavailable rather than assigned fabricated parts.
Components are recursively expanded, stopping at atomic entries and cycles.

The scoring formula follows FASPell (Hong et al., 2019), §2.2.1:
https://aclanthology.org/D19-5522/

This implementation uses component-level IDS, not FASPell's stroke-level IDS.
It is an adaptation of the visual similarity metric, not a reproduction of the
paper's spell checker or its reported experimental performance.


# Character pronunciation and definitions

`dictionary.txt` was downloaded on 2026-11-19 from:
https://raw.githubusercontent.com/skishore/makemeahanzi/master/dictionary.txt

Its unmodified upstream terms are preserved in `DICTIONARY-COPYING.txt`.
The dictionary is derived from Unihan and CJKlib and distributed under LGPLv3
or later. License text is retained in `../dist/DICTIONARY-LICENSE.txt` and
`../dist/DICTIONARY-GPL.txt`, with both embedded in the portable page.
The original full dictionary is retained here for offline rebuilding.
Only collection characters are exported to the website. Definitions supplement
characters without standalone cards; pinyin supplements missing card readings.
Pronunciation comparison uses all dictionary readings.
