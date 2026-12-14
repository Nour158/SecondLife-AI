"""Download official graph files; repoDB CSV is obtained from its official portal."""
from pathlib import Path
from urllib.request import urlretrieve
P=Path('data'); P.mkdir(exist_ok=True)
base='https://raw.githubusercontent.com/hetio/hetionet/main/hetnet/tsv/'
for f in ['hetionet-v1.0-nodes.tsv','hetionet-v1.0-edges.sif.gz']:
    if not (P/f).exists():
        try: urlretrieve(base+f, P/f)
        except Exception as e:
            (P/f).unlink(missing_ok=True)
            print(f'Could not download {f}: {e}. Obtain it from https://github.com/hetio/hetionet/tree/main/hetnet/tsv')
print('Download full repoDB CSV from https://unmtid-shinyapps.net/shiny/repodb/ and save as data/repodb.csv')
