from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field
from typing import List, Union

from poke_env.battle.move import Move
from poke_env.battle.pokemon import Pokemon


class BattleOrder:
    def __str__(self) -> str:
        return self.message

    @property
    @abstractmethod
    def message(self) -> str:
        pass

    def __eq__(self, other) -> bool:
        return isinstance(other, BattleOrder) and self.message == other.message


class ForfeitBattleOrder(BattleOrder):
    @property
    def message(self) -> str:
        return "/forfeit"


class _EmptyBattleOrder(BattleOrder):
    @property
    def message(self) -> str:
        return ""


@dataclass
class SingleBattleOrder(BattleOrder):
    order: Union[Move, Pokemon, str]
    mega: bool = False
    z_move: bool = False
    dynamax: bool = False
    terastallize: bool = False
    move_target: int = 0

    @property
    def message(self) -> str:
        """TODO: Implement this function"""
        if isinstance(self.order, str):
            if self.order.startswith("/choose "):
                return self.order
            return f"/choose {self.order}"
        
        if isinstance(self.order, Move):
            message = self.order.id
            if self.move_target:
                message += f" {self.move_target}"
            if self.mega:
                message += " mega"
            elif self.z_move:
                message += " zmove"
            elif self.dynamax:
                message += " dynamax"
            elif self.terastallize:
                message += " terastallize"
            return f"/choose {message}"
        
        if isinstance(self.order, Pokemon):
            return f"/choose switch {self.order.id}"
        
        return ""


class PassBattleOrder(SingleBattleOrder):
    def __init__(self):
        super().__init__("/choose pass")


@dataclass
class DoubleBattleOrder(BattleOrder):
    first_order: SingleBattleOrder = field(default_factory=PassBattleOrder)
    second_order: SingleBattleOrder = field(default_factory=PassBattleOrder)

    @property
    def message(self) -> str:
        first_msg = self.first_order.message
        second_msg = self.second_order.message
        
        # Remove the "/choose " prefix from each message
        if first_msg.startswith("/choose "):
            first_msg = first_msg[8:]  # len("/choose ") = 8
        if second_msg.startswith("/choose "):
            second_msg = second_msg[8:]
        
        return f"/choose {first_msg}, {second_msg}"

    @staticmethod
    def join_orders(first_orders: List[SingleBattleOrder], second_orders:
        List[SingleBattleOrder]) -> List[DoubleBattleOrder]:
        result = []
        for first in first_orders:
            for second in second_orders:
                result.append(DoubleBattleOrder(first_order=first, second_order=second))
        return result


class DefaultBattleOrder(SingleBattleOrder):
    def __init__(self):
        super().__init__("/choose default")
