"""This module defines the ConstantTeambuilder class, which is a subclass of
ShowdownTeamBuilder that yields a constant team.
"""

from typing import List

from poke_env.teambuilder.teambuilder import Teambuilder
from poke_env.teambuilder.teambuilder_pokemon import TeambuilderPokemon


class ConstantTeambuilder(Teambuilder):
    def __init__(self, team: str):
        if "|" in team:
            pass
        else:
            pass

        self.packed_team = self.join_team(self._mons)

    def yield_team(self) -> str:
        return self.packed_team

    @property
    @property
    def team(self) -> List[TeambuilderPokemon]:
        """TODO: Implement this function"""
        return self._mons
