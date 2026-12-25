from typing import Dict, Optional


class NoTaggedCostError(Exception):
    pass


class CloudCostAllocator:
    """Rateia custos de nuvem entre times, distribuindo os custos de
    recursos COMPARTILHADOS ou nao marcados (sem tag de time) de forma
    proporcional ao uso ja identificado de cada time -- o problema
    classico de FinOps de alocacao de custo: nem todo recurso de uma
    conta de nuvem tem uma tag de time clara (ex: um load balancer
    compartilhado, um orcamento de rede, um recurso criado antes da
    politica de tags existir), mas o custo total ainda precisa ser
    atribuido a alguem para que cada time veja o custo real de sua
    operacao.

    A alocacao proporcional (em vez de, por exemplo, dividir igualmente
    entre todos os times) e mais justa: um time que ja representa 80%
    do uso identificado provavelmente tambem responde por uma fracao
    proxima disso do uso nao identificado, nao por uma fracao igual a
    de um time pequeno.
    """

    def __init__(self):
        self._tagged_costs: Dict[str, float] = {}
        self._shared_cost: float = 0.0

    def add_resource_cost(self, resource_id: str, team: Optional[str], cost: float) -> None:
        if cost < 0:
            raise ValueError("cost nao pode ser negativo")

        if team is None:
            self._shared_cost += cost
        else:
            self._tagged_costs[team] = self._tagged_costs.get(team, 0.0) + cost

    def allocate(self) -> Dict[str, float]:
        """Retorna o custo total alocado a cada time: o custo
        diretamente marcado para o time, mais sua fracao proporcional
        do custo compartilhado (nao marcado), com base na fracao do
        custo total marcado que o time representa.

        Levanta `NoTaggedCostError` se houver custo compartilhado a
        distribuir mas nenhum custo marcado de nenhum time -- nesse
        caso nao ha base proporcional para a distribuicao, e dividir
        igualmente seria uma decisao de negocio que este metodo nao
        deve tomar silenciosamente.
        """
        total_tagged = sum(self._tagged_costs.values())

        if self._shared_cost > 0 and total_tagged == 0:
            raise NoTaggedCostError(
                "ha custo compartilhado a distribuir, mas nenhum custo marcado de time "
                "para servir de base proporcional"
            )

        allocation: Dict[str, float] = {}
        for team, tagged_cost in self._tagged_costs.items():
            share = tagged_cost / total_tagged if total_tagged > 0 else 0.0
            allocation[team] = tagged_cost + share * self._shared_cost

        return allocation

    def total_cost(self) -> float:
        return sum(self._tagged_costs.values()) + self._shared_cost
