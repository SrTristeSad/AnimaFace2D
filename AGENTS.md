# Regras permanentes para agentes de programação

Este arquivo vale para qualquer agente de IA ou pessoa que altere este repositório. Leia antes de qualquer alteração.

## Escopo

1. O projeto é **exclusivamente 2D**. Não introduza malhas, modelos, blendshapes, personagens ou renderização 3D, nem reconstrução tridimensional de rostos.
2. **Rust é proibido.** Não adicione dependências, código ou ferramentas em Rust.
3. O CrazyTalk 8 é **referência funcional**. Não copie código, textos, ícones, recursos gráficos ou pacotes proprietários da Reallusion.
4. Não adicione dependência de serviço de nuvem, de internet ou de API paga. Funcionalidades de áudio, lip sync e exportação devem funcionar offline.
5. Docker não pode ser requisito de instalação.

## Fases

6. Não inicie a Fase B (identidade própria) nem a Fase C (expansão autoral) sem autorização explícita do responsável pelo projeto.
7. Não modifique decisões autorais, como nome, direção artística ou escopo, sem aprovação.

## Qualidade

8. **Não regrida funcionalidades.** Não remova recurso implementado sem registro e aprovação.
9. **Não crie funcionalidades fictícias.** Botão sem comportamento real não conta como funcionalidade. Não use dados simulados como se fossem resultados reais.
10. **Não declare teste aprovado sem executá-lo.** Se um teste não puder ser executado, registre o motivo em `TESTING.md`.
11. **Não declare desempenho sem medir.** Registre hardware, método e resultado.
12. **Investigue a causa antes de corrigir.** Correções temporárias que mascaram o erro não são aceitas.
13. Não esconda erros. Exceções devem ser registradas no log de erros do projeto.

## Documentação

14. Toda alteração que muda comportamento, arquitetura, dependências ou estado de funcionalidade deve atualizar a documentação correspondente:
    - `FEATURE_PARITY.md` para estados de recurso.
    - `DEVELOPMENT_STATUS.md` para o progresso da etapa.
    - `TECH_DECISIONS.md` para novas dependências ou decisões técnicas.
    - `CHANGELOG.md` para qualquer mudança notável.
    - `THIRD_PARTY_NOTICES.md` para qualquer biblioteca distribuída.
15. Não use percentuais de conclusão arbitrários. O progresso é calculado a partir da matriz `FEATURE_PARITY.md`.
16. Diferencie explicitamente o que foi **executado** do que foi apenas **planejado**.

## Decisões preservadas

17. Decisões registradas em `TECH_DECISIONS.md` com status **Aceita** não podem ser alteradas sem nova decisão documentada.
18. Decisões com status **Proposta** podem ser ajustadas na etapa indicada, com registro do motivo e dos dados usados.

## Controle de versão

19. Use commits pequenos, cada um com uma alteração coerente.
20. Não publique credenciais, chaves, arquivos temporários nem caches.
21. Não publique recursos proprietários.
22. Não envie alterações diretamente para a branch principal sem autorização do responsável. Quando houver autorização, teste antes de publicar.

## Ordem de trabalho

23. Siga a ordem de etapas em `ROADMAP.md`. A ordem pode mudar por dependência técnica, desde que a mudança seja documentada e não elimine funcionalidades.
24. Antes de implementar, confirme que a funcionalidade está registrada em `FEATURE_PARITY.md` com a fonte documental.
25. Não invente comportamento do CrazyTalk. Se a documentação não confirma, marque como "Não confirmado" e pergunte.
