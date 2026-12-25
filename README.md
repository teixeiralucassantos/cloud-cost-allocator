# Cloud Cost Allocator

Rateia custos de nuvem entre times, distribuindo os custos de recursos
compartilhados ou nao marcados (sem tag de time) de forma proporcional
ao uso ja identificado de cada time — o problema classico de FinOps de
alocacao de custo.

## Funcionalidades

- `add_resource_cost(resource_id, team, cost)`: registra o custo de um
  recurso, marcado para um time especifico ou sem time (`team=None`,
  custo compartilhado).
- `allocate()`: retorna o custo total alocado a cada time — custo
  diretamente marcado mais a fracao proporcional do custo compartilhado
  baseada na participacao do time no custo total marcado.
- `total_cost()`: soma de todos os custos registrados, marcados e
  compartilhados.

## Problema resolvido

Em uma conta de nuvem com multiplos times, nem todo recurso tem uma tag
de time clara: um load balancer compartilhado, um orcamento de rede, um
recurso criado antes de uma politica de tags existir. Ignorar esses
custos na hora de reportar o gasto de cada time subestima o custo real;
dividi-los igualmente entre todos os times e injusto quando os times
tem tamanhos e usos muito diferentes. A alocacao proporcional resolve
isso distribuindo o custo compartilhado na mesma proporcao que cada
time ja representa no custo diretamente identificado — um time que
responde por 80% do uso marcado provavelmente tambem responde por uma
fracao proxima disso do uso nao identificado.

## Arquitetura

- `src/cost_allocator/allocator.py` — `CloudCostAllocator`: acumula
  `_tagged_costs` (por time) e `_shared_cost` (total) separadamente;
  `allocate()` calcula a fracao de cada time sobre o total marcado e a
  aplica ao custo compartilhado, levantando `NoTaggedCostError` quando
  ha custo compartilhado mas nenhuma base proporcional para distribui-lo.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from cost_allocator.allocator import CloudCostAllocator

allocator = CloudCostAllocator()
for recurso in faturamento_mensal_da_conta_de_nuvem():
    allocator.add_resource_cost(recurso.id, team=recurso.tag_de_time, cost=recurso.custo)

custo_por_time = allocator.allocate()
for time, custo in custo_por_time.items():
    print(f"{time}: R$ {custo:.2f}")
```

## Testes

```powershell
pytest -v
```

10 testes cobrindo alocacao direta por tag, distribuicao proporcional
de custo compartilhado, soma de multiplos recursos do mesmo time,
ausencia de custo compartilhado, erro quando ha custo compartilhado sem
nenhuma base marcada, ausencia total de recursos, soma total de custos,
consistencia entre alocacao e total, custo negativo e um unico time
absorvendo todo o compartilhado.

## Limitacoes conhecidas

- A proporcionalidade e baseada apenas no custo ja marcado; nao
  considera fatores de uso mais precisos (ex: numero de requisicoes
  reais a um load balancer compartilhado) quando disponiveis.
- Nao suporta hierarquias de times (sub-times dentro de um time maior)
  nem alocacao por centro de custo multi-nivel.

## Licenca

MIT
