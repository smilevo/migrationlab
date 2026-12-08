# Migration Lab

**Main author: Hussein Alrubaye.** All of this work is his first and foremost.

Look up how developers replaced one Java library with another, method by method.
Site: https://smilevo.github.io/migrationlab/

- 10 library pairs and 281 validated method mappings, from a March 2021 database snapshot
- Static site: `index.html` works without a server; `data.json` is the same data

## Pages
Search, Library Level, Method Level (Qualitative Analysis, Web Services), Tools, Publications, About.

## Credits
Hussein Alrubaye (main author). Research paper co-authors: Mohamed Wiem Mkaouer and Ali Ouni.
Hosted by the SMILE lab.

## License
Code: [MIT](LICENSE). Data: [CC BY 4.0](LICENSE-DATA.md). Both require crediting Hussein Alrubaye.

## Cite
```bibtex
@inproceedings{alrubaye2019use,
  title={On the use of information retrieval to automate the detection of third-party java library migration at the method level},
  author={Alrubaye, Hussein and Mkaouer, Mohamed Wiem and Ouni, Ali},
  booktitle={2019 IEEE/ACM 27th International Conference on Program Comprehension (ICPC)},
  pages={347--357},
  year={2019},
  organization={IEEE}
}
```

## Rebuild
`python3 scripts/load.py dump.sql fm.sqlite && python3 scripts/build.py fm.sqlite scripts/template.html . && python3 scripts/pages.py fm.sqlite scripts/template.html .`
The database dump is not part of this repository: it contains developer information.
