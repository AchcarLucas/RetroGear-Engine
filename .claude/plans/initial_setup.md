# Análise do projeto e criação de configuração Claude Code

Quero que você faça uma análise completa deste projeto antes de implementar qualquer alteração.

O objetivo é configurar o Claude Code para que ele compreenda profundamente o projeto e consiga trabalhar seguindo minha maneira de desenvolver, minhas convenções e o padrão visual já existente.

## Exclusão de arquivos ignorados pelo Git

Durante toda a análise do projeto, respeite integralmente as regras do `.gitignore`.

- Não analise arquivos e diretórios ignorados pelo Git.
- Não leia o conteúdo de arquivos ignorados.
- Não utilize arquivos ignorados como referência para identificar arquitetura, padrões de código ou identidade visual.
- Considere também as regras de `.git/info/exclude` e os arquivos globais de exclusão do Git.
- Utilize `git status --short --ignored` e `git check-ignore` quando necessário para verificar o que está sendo ignorado.
- Não altere o `.gitignore` existente.
- Não remova nem modifique arquivos ignorados.

**Importante:** a análise deve considerar somente arquivos versionados ou não ignorados pelo Git, respeitando também os arquivos não rastreados que façam parte do projeto.

## 1. Análise do projeto

Explore o projeto inteiro, incluindo:

- Estrutura de diretórios e arquivos.
- Arquitetura e organização do código.
- Linguagens, frameworks, bibliotecas e ferramentas utilizadas.
- Responsabilidade de cada módulo e componente.
- Fluxo de execução do projeto.
- Sistemas e mecânicas implementados.
- Padrões de nomenclatura.
- Organização de funções, classes e arquivos.
- Convenções de comentários e documentação.
- Tratamento de erros.
- Padrões de reutilização de código.
- Forma como os recursos e assets são organizados.
- Configurações de build, execução e testes.

Não analise somente os arquivos principais. Explore também exemplos existentes, implementações menores e arquivos de configuração.

## 2. Aprenda minha maneira de programar

Quero que você identifique meu estilo de desenvolvimento a partir do código existente.

Observe especialmente:

- Como organizo o código.
- Como nomeio variáveis, funções, classes e arquivos.
- Como separo responsabilidades.
- Como estruturo funções e métodos.
- Como faço validações e tratamento de erros.
- Como utilizo comentários.
- Como implemento novas funcionalidades.
- Quais bibliotecas e soluções costumo preferir.
- Quais padrões devo evitar.

Não invente convenções que não estejam presentes no projeto.

Quando encontrar padrões diferentes, identifique-os e tente determinar qual é o padrão predominante.

A partir dessa análise, estabeleça regras para que futuras implementações sigam o estilo já utilizado, sem introduzir mudanças arquiteturais desnecessárias.

## 3. Analise a identidade visual e a Pixel Art

Este projeto trabalha com Pixel Art.

Analise os assets existentes e procure identificar:

- Resolução e dimensões dos sprites.
- Paleta de cores.
- Quantidade de cores utilizada.
- Estilo artístico.
- Nível de detalhes.
- Contornos e sombreamento.
- Proporções dos personagens e objetos.
- Escala dos elementos.
- Tilesets e organização dos cenários.
- Animações e quantidade de frames.
- Consistência visual entre os assets.

Quero que você aprenda a identidade visual existente para que novos assets não pareçam pertencer a outro jogo.

Não modifique os assets durante essa etapa.

## 4. Criação da configuração Claude Code

Depois da análise, crie a estrutura `.claude/` na raiz do projeto.

Crie um `CLAUDE.md` contendo as instruções permanentes do projeto:

- Descrição e objetivo do projeto.
- Arquitetura e estrutura de diretórios.
- Tecnologias utilizadas.
- Convenções de programação identificadas.
- Meu estilo de desenvolvimento.
- Regras para implementação de funcionalidades.
- Padrões de organização dos assets.
- Identidade visual do projeto.
- Comandos para executar, testar e validar o projeto.
- Restrições e práticas que devem ser evitadas.

Mantenha o CLAUDE.md objetivo. Não coloque documentação extensa que possa ser separada em Skills.

## 5. Criação de Skill: Pixel Art

Crie uma Skill especializada em Pixel Art que pode ser usado em um MCP de criação de imagem.

Local:

`.claude/skills/pixel-art/SKILL.md`

Essa Skill deverá ensinar você a trabalhar profissionalmente com Pixel Art.

Inclua conhecimentos e procedimentos sobre:

### Fundamentos de Pixel Art
- Resolução e escala.
- Silhuetas.
- Paletas de cores.
- Teoria das cores.
- Contraste.
- Luz e sombra.
- Dithering.
- Anti-aliasing manual.
- Pixel clusters.
- Contornos.
- Perspectiva e proporções.

### Criação de assets
- Personagens.
- Inimigos.
- Objetos e itens.
- Cenários.
- Tilesets.
- Backgrounds.
- Interfaces e ícones.
- Efeitos visuais.

### Animações
- Sprite sheets.
- Frame-by-frame.
- Idle.
- Walk.
- Run.
- Attack.
- Jump.
- Death.
- Efeitos animados.
- Timing, spacing e consistência entre frames.

### Regras fundamentais da Skill

A Skill deverá sempre:

1. Respeitar a identidade visual do projeto.
2. Analisar assets existentes antes de criar novos.
3. Reutilizar paletas e proporções existentes quando apropriado.
4. Evitar misturar estilos artísticos.
5. Evitar escalas inconsistentes.
6. Preservar a nitidez dos pixels.
7. Não aplicar filtros que produzam blur ou suavização indesejada.
8. Considerar o uso final do asset dentro do jogo.
9. Organizar os arquivos de maneira consistente com o projeto.
10. Validar visualmente os assets produzidos.

## 6. Documentação complementar

Se necessário, crie arquivos de referência dentro da pasta da Skill, por exemplo:

- `references/pixel-art-fundamentals.md`
- `references/animation-guide.md`
- `references/project-art-style.md`

Não duplique informações desnecessariamente.

O arquivo `project-art-style.md` deve documentar a identidade visual observada nos assets reais do projeto, e não um estilo genérico inventado.

## 7. Regras de segurança e execução

- Não modifique funcionalidades existentes.
- Não altere assets existentes.
- Não instale dependências sem autorização.
- Não remova arquivos.
- Não sobrescreva configurações existentes sem antes analisá-las.
- Não crie documentação baseada em suposições.
- Não invente comandos de execução ou testes.
- Preserve arquivos e convenções já existentes.
- Caso já exista uma configuração Claude Code, aproveite-a e evolua-a em vez de substituí-la.

## 8. Relatório final

Ao terminar, apresente:

1. Resumo da arquitetura identificada.
2. Meu padrão de desenvolvimento identificado.
3. Identidade visual identificada.
4. Arquivos criados e suas respectivas responsabilidades.
5. Estrutura final da pasta `.claude/`.
6. Como utilizar a Skill de Pixel Art.
7. Pontos que não puderam ser verificados.
8. Recomendações para melhorar o conhecimento do Claude sobre o projeto.

**Importante:** não comece criando arquivos imediatamente. Primeiro faça a análise, apresente suas conclusões e a estrutura proposta. Aguarde minha aprovação antes de criar ou modificar qualquer arquivo.