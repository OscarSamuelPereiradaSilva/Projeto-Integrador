# Cardápio IF Baiano - CRUD (Projeto Integrador)

Campus Senhor do Bonfim. Executar: `python main.py` (só biblioteca padrão).
Dados salvos em `dados/*.json` (criados automaticamente).

## Divisão por integrante (para commits individuais)

| Integrante | Arquivos |
|---|---|
| Oscar | `config.py`, `armazenamento.py`, `utilitarios.py`, `seguranca.py`, `usuarios.py` |
| David | `produtos.py`, `cardapios.py` |
| Gustavo | `avisos.py`, `sugestoes.py`, `main.py`, `README.md`, `.gitignore` |

## Como enviar cada parte (exemplo do Oscar)

```
git clone <link-do-repositorio-privado>
cd <pasta>
# copie só os seus arquivos para a pasta
git add config.py armazenamento.py utilitarios.py seguranca.py usuarios.py
git commit -m "Oscar: persistência em JSON, segurança e CRUD de usuários"
git push
```
Faça commits menores (um por arquivo ou função) para o histórico mostrar o trabalho de cada um.
Quem for o último a enviar deve rodar `git pull` antes do `git push`.

## Repositório
Privado, com Oscar, David e Gustavo como colaboradores (Settings > Collaborators).
