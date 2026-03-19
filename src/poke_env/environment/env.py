"""This module defines a player class with the Gymnasium API on the main thread.
For a black-box implementation consider using the module env_player.
"""

import asyncio
import time
from abc import abstractmethod
from concurrent.futures import Future
from typing import Any, Awaitable, Dict, Generic, List, Optional, Tuple, TypeVar, Union
from weakref import WeakKeyDictionary

from gymnasium.spaces import Space
from gymnasium.utils import seeding
from numpy.random import Generator
from pettingzoo.utils.env import ParallelEnv  # type: ignore[import-untyped]

from poke_env.battle.abstract_battle import AbstractBattle
from poke_env.battle.battle import Battle
from poke_env.battle.double_battle import DoubleBattle
from poke_env.battle.pokemon import Pokemon
from poke_env.concurrency import POKE_LOOP, create_in_poke_loop
from poke_env.player.battle_order import (
    BattleOrder,
    DoubleBattleOrder,
    ForfeitBattleOrder,
    _EmptyBattleOrder,
)
from poke_env.player.player import Player
from poke_env.ps_client import AccountConfiguration
from poke_env.ps_client.server_configuration import (
    LocalhostServerConfiguration,
    ServerConfiguration,
)
from poke_env.teambuilder.teambuilder import Teambuilder

ItemType = TypeVar("ItemType")
ObsType = TypeVar("ObsType")
ActionType = TypeVar("ActionType")


class _AsyncQueue(Generic[ItemType]):
    def __init__(self, queue: asyncio.Queue[ItemType]):
        self.queue = queue

    async def async_get(self) -> ItemType:
        return await self.queue.get()

    def get(self, timeout: Optional[float] = None) -> ItemType:
        res = asyncio.run_coroutine_threadsafe(
            asyncio.wait_for(self.async_get(), timeout), POKE_LOOP
        )
        return res.result()

    def race_get(self, *events: asyncio.Event) -> Optional[ItemType]:
        async def _race_get() -> Optional[ItemType]:
            get_task = asyncio.create_task(self.async_get())
            wait_tasks = [asyncio.create_task(e.wait()) for e in events]
            done, pending = await asyncio.wait(
                {get_task, *wait_tasks}, return_when=asyncio.FIRST_COMPLETED
            )
            for p in pending:
                p.cancel()
            if get_task in done:
                return get_task.result()
            else:
                return None

        res = asyncio.run_coroutine_threadsafe(_race_get(), POKE_LOOP)
        return res.result()

    async def async_put(self, item: ItemType):
        await self.queue.put(item)

    def put(self, item: ItemType):
        task = asyncio.run_coroutine_threadsafe(self.queue.put(item), POKE_LOOP)
        task.result()

    def empty(self):
        return self.queue.empty()


class _EnvPlayer(Player):
    battle_queue: _AsyncQueue[AbstractBattle]
    order_queue: _AsyncQueue[BattleOrder]

    def __init__(
        self, *args: Any, choose_on_teampreview: bool | None = None, **kwargs: Any
    ):
        super().__init__(*args, **kwargs)
        if choose_on_teampreview is None:
            self.logger.warning(
                "choose_on_teampreview arg was not set in environment - by default, teampreview decisions will be made randomly."
            )
        self._choose_on_teampreview = choose_on_teampreview or False
        self.battle_queue = _AsyncQueue(create_in_poke_loop(asyncio.Queue, 1))
        self.order_queue = _AsyncQueue(create_in_poke_loop(asyncio.Queue, 1))
        self.battle: Optional[AbstractBattle] = None

    def choose_move(self, battle: AbstractBattle) -> Awaitable[BattleOrder]:
        return self._choose_move(battle)

    async def _choose_move(self, battle: AbstractBattle) -> BattleOrder:
        if not self.battle or self.battle.finished:
            self.battle = battle
        assert self.battle.battle_tag == battle.battle_tag
        await self.battle_queue.async_put(battle)
        order = await self.order_queue.async_get()
        return order

    def teampreview(self, battle: AbstractBattle) -> Awaitable[str]:
        return self._teampreview(battle)

    async def _teampreview(self, battle: AbstractBattle) -> str:
        if not self._choose_on_teampreview:
            return self.random_teampreview(battle)
        elif isinstance(battle, Battle):
            return self.random_teampreview(battle)
        elif isinstance(battle, DoubleBattle):
            if battle.format is None or "vgc" not in battle.format:
                return self.random_teampreview(battle)
            species = [p.base_species for p in battle.team.values()]
            # derive first pair of teampreview selections from first order
            order1 = await self._choose_move(battle)
            if isinstance(order1, (ForfeitBattleOrder, _EmptyBattleOrder)):
                return order1.message
            assert isinstance(order1, DoubleBattleOrder)
            assert isinstance(order1.first_order.order, Pokemon)
            assert isinstance(order1.second_order.order, Pokemon)
            action1 = species.index(order1.first_order.order.base_species) + 1
            action2 = species.index(order1.second_order.order.base_species) + 1
            list(battle.team.values())[action1 - 1]._selected_in_teampreview = True
            list(battle.team.values())[action2 - 1]._selected_in_teampreview = True
            # derive second pair of teampreview selections from second order
            order2 = await self._choose_move(battle)
            if isinstance(order2, (ForfeitBattleOrder, _EmptyBattleOrder)):
                return order2.message
            assert isinstance(order2, DoubleBattleOrder)
            assert isinstance(order2.first_order.order, Pokemon)
            assert isinstance(order2.second_order.order, Pokemon)
            action3 = species.index(order2.first_order.order.base_species) + 1
            action4 = species.index(order2.second_order.order.base_species) + 1
            list(battle.team.values())[action3 - 1]._selected_in_teampreview = True
            list(battle.team.values())[action4 - 1]._selected_in_teampreview = True
            return f"/team {action1}{action2}{action3}{action4}"
        else:
            raise TypeError()

    def _battle_finished_callback(self, battle: AbstractBattle):
        asyncio.run_coroutine_threadsafe(self.battle_queue.async_put(battle), POKE_LOOP)


class PokeEnv(ParallelEnv[str, ObsType, ActionType]):
    """
    Base class implementing the PettingZoo API on the main thread.
    """

    metadata = {"render_modes": ["human"], "name": "poke_env"}

    def __init__(self, *, account_configuration1: Optional[
        AccountConfiguration]=None, account_configuration2: Optional[
        AccountConfiguration]=None, avatar: Optional[int]=None,
        battle_format: str='gen8randombattle', log_level: Optional[int]=
        None, save_replays: Union[bool, str]=False, server_configuration:
        Optional[ServerConfiguration]=LocalhostServerConfiguration,
        accept_open_team_sheet: Optional[bool]=False,
        start_timer_on_battle_start: bool=False, start_listening: bool=True,
        open_timeout: Optional[float]=10.0, ping_interval: Optional[float]=
        20.0, ping_timeout: Optional[float]=20.0, challenge_timeout:
        Optional[float]=60.0, team: Optional[Union[str, Teambuilder]]=None,
        choose_on_teampreview: (bool | None)=None, fake: bool=False, strict:
        bool=True):
        """
        :param account_configuration: Player configuration. If empty, defaults to an
            automatically generated username with no password. This option must be set
            if the server configuration requires authentication.
        :type account_configuration: AccountConfiguration, optional
        :param avatar: Player avatar id. Optional.
        :type avatar: int, optional
        :param battle_format: Name of the battle format this player plays. Defaults to
            gen8randombattle.
        :type battle_format: Optional, str. Default to randombattles, with specifics
            varying per class.
        :param log_level: The player's logger level.
        :type log_level: int. Defaults to logging's default level.
        :param save_replays: Whether to save battle replays. Can be a boolean, where
            True will lead to replays being saved in a potentially new /replay folder,
            or a string representing a folder where replays will be saved.
        :type save_replays: bool or str
        :param server_configuration: Server configuration. Defaults to Localhost Server
            Configuration.
        :type server_configuration: ServerConfiguration, optional
        :param start_listening: Whether to start listening to the server. Defaults to
            True.
        :type start_listening: bool
        :param accept_open_team_sheet: Whether to automatically start the battle with
            open team sheets on. Defaults to False.
        :param start_timer_on_battle_start: Whether to automatically start the battle
            timer on battle start. Defaults to False.
        :type start_timer_on_battle_start: bool
        :param open_timeout: How long to wait for a timeout when connecting the socket
            (important for backend websockets.
            Increase only if timeouts occur during runtime).
            If None connect will never time out.
        :type open_timeout: float, optional
        :param ping_interval: How long between keepalive pings (Important for backend
            websockets). If None, disables keepalive entirely.
        :type ping_interval: float, optional
        :param ping_timeout: How long to wait for a timeout of a specific ping
            (important for backend websockets.
            Increase only if timeouts occur during runtime).
            If None pings will never time out.
        :type challenge_timeout: float, optional
        :param challenge_timeout: How long to wait for agents to challenge.
            If None agent challenging will never time out.
        :type ping_timeout: float, optional
        :param team: The team to use for formats requiring a team. Can be a showdown
            team string, a showdown packed team string, of a ShowdownTeam object.
            Defaults to None.
        :type team: str or Teambuilder, optional
        :param choose_on_teampreview: Controls switch-action-based team preview
            selection in formats that support it. If True, team preview uses
            environment actions to pick leads. If False, team preview defaults to
            a random order. If None, it behaves as False (with a warning).
        :type choose_on_teampreview: bool | None
        :param fake: If true, action-order converters will try to avoid returning a default
            output if at all possible, even if the output isn't a legal decision. Defaults
            to False.
        :type fake: bool
        :param strict: If true, action-order converters will throw an error if the move is
            illegal. Otherwise, it will return default. Defaults to True.
        :type: strict: bool
        """
        super().__init__()
        
        self._account_configuration1 = account_configuration1
        self._account_configuration2 = account_configuration2
        self._avatar = avatar
        self._battle_format = battle_format
        self._log_level = log_level
        self._save_replays = save_replays
        self._server_configuration = server_configuration
        self._accept_open_team_sheet = accept_open_team_sheet
        self._start_timer_on_battle_start = start_timer_on_battle_start
        self._start_listening = start_listening
        self._open_timeout = open_timeout
        self._ping_interval = ping_interval
        self._ping_timeout = ping_timeout
        self._challenge_timeout = challenge_timeout
        self._team = team
        self._choose_on_teampreview = choose_on_teampreview
        self._fake = fake
        self._strict = strict
        
        self.agents = [f"agent_{i}" for i in range(2)]
        self.possible_agents = self.agents.copy()
        
        self._player1: Optional[_EnvPlayer] = None
        self._player2: Optional[_EnvPlayer] = None
        self._current_battle: Optional[AbstractBattle] = None
        self._battle_finished_event: Optional[asyncio.Event] = None
        self._truncation: bool = False
        self._seed = None
        self._rng: Optional[Generator] = None

    def step(self, actions: Dict[str, ActionType]) ->Tuple[Dict[str,
        ObsType], Dict[str, float], Dict[str, bool], Dict[str, bool], Dict[
        str, Dict[str, Any]]]:
        """TODO: Implement this function"""
        pass

    def reset(self, seed: Optional[int]=None, options: Optional[Dict[str,
        Any]]=None) ->Tuple[Dict[str, ObsType], Dict[str, Dict[str, Any]]]:
        """TODO: Implement this function"""
        pass

    def render(self, mode: str='human'):
        """TODO: Implement this function"""
        pass

    def close(self, force: bool=True, wait: bool=True):
        """TODO: Implement this function"""
        pass

    def observation_space(self, agent: str) ->Space[ObsType]:
        """TODO: Implement this function"""
        pass

    def action_space(self, agent: str) ->Space[ActionType]:
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def calc_reward(self, battle: AbstractBattle) ->float:
        """
        Returns the reward for the current battle state.

        :param battle: The current battle state.
        :type battle: AbstractBattle

        :return: The reward for battle.
        :rtype: float
        """
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def embed_battle(self, battle: AbstractBattle) ->ObsType:
        """
        Returns the embedding of the current battle state in a format compatible with
        the Gymnasium API.

        :param battle: The current battle state.
        :type battle: AbstractBattle

        :return: The embedding of the current battle state.
        """
        """TODO: Implement this function"""
        pass

    @staticmethod
    @abstractmethod
    def action_to_order(action: ActionType, battle: Any, fake: bool=False,
        strict: bool=True) ->BattleOrder:
        """
        Returns the BattleOrder relative to the given action.

        :param action: The action to take.
        :type action: ActionType
        :param battle: The current battle state
        :type battle: AbstractBattle
        :param fake: If true, action-order converters will try to avoid returning a default
            output if at all possible, even if the output isn't a legal decision. Defaults
            to False.
        :type fake: bool
        :param strict: If true, action-order converters will throw an error if the move is
            illegal. Otherwise, it will return default. Defaults to True.
        :type strict: bool

        :return: The battle order for the given action in context of the current battle.
        :rtype: BattleOrder
        """
        """TODO: Implement this function"""
        pass

    @staticmethod
    @abstractmethod
    def order_to_action(order: BattleOrder, battle: Any, fake: bool=False,
        strict: bool=True) ->ActionType:
        """
        Returns the action relative to the given BattleOrder.

        :param order: The order to take.
        :type order: BattleOrder
        :param battle: The current battle state
        :type battle: AbstractBattle
        :param fake: If true, action-order converters will try to avoid returning a default
            output if at all possible, even if the output isn't a legal decision. Defaults
            to False.
        :type fake: bool
        :param strict: If true, action-order converters will throw an error if the move is
            illegal. Otherwise, it will return default. Defaults to True.
        :type strict: bool

        :return: The action for the given battle order in context of the current battle.
        :rtype: ActionType
        """
        """TODO: Implement this function"""
        pass

    def reward_computing_helper(self, battle: AbstractBattle, *,
        fainted_value: float=0.0, hp_value: float=0.0, number_of_pokemons:
        int=6, starting_value: float=0.0, status_value: float=0.0,
        victory_value: float=1.0) ->float:
        """A helper function to compute rewards.

        The reward is computed by computing the value of a game state, and by comparing
        it to the last state.

        State values are computed by weighting different factor. Fainted pokemons,
        their remaining HP, inflicted statuses and winning are taken into account.

        For instance, if the last time this function was called for battle A it had
        a state value of 8 and this call leads to a value of 9, the returned reward will
        be 9 - 8 = 1.

        Consider a single battle where each player has 6 pokemons. No opponent pokemon
        has fainted, but our team has one fainted pokemon. Three opposing pokemons are
        burned. We have one pokemon missing half of its HP, and our fainted pokemon has
        no HP left.

        The value of this state will be:

        - With fainted value: 1, status value: 0.5, hp value: 1:
            = - 1 (fainted) + 3 * 0.5 (status) - 1.5 (our hp) = -1
        - With fainted value: 3, status value: 0, hp value: 1:
            = - 3 + 3 * 0 - 1.5 = -4.5

        :param battle: The battle for which to compute rewards.
        :type battle: AbstractBattle
        :param fainted_value: The reward weight for fainted pokemons. Defaults to 0.
        :type fainted_value: float
        :param hp_value: The reward weight for hp per pokemon. Defaults to 0.
        :type hp_value: float
        :param number_of_pokemons: The number of pokemons per team. Defaults to 6.
        :type number_of_pokemons: int
        :param starting_value: The default reference value evaluation. Defaults to 0.
        :type starting_value: float
        :param status_value: The reward value per non-fainted status. Defaults to 0.
        :type status_value: float
        :param victory_value: The reward value for winning. Defaults to 1.
        :type victory_value: float
        :return: The reward.
        :rtype: float
        """
        """TODO: Implement this function"""
        pass

    def get_additional_info(self) ->Dict[str, Dict[str, Any]]:
        """
        Returns additional info for the reset method.
        Override only if you really need it.

        :return: Additional information as a Dict
        :rtype: Dict
        """
        """TODO: Implement this function"""
        pass

    @staticmethod
    def calc_term_trunc(battle: AbstractBattle):
        """TODO: Implement this function"""
        pass

    def reset_battles(self):
        """Resets the player's inner battle tracker."""
        """TODO: Implement this function"""
        pass

    def done(self, timeout: Optional[int]=None) ->bool:
        """
        Returns True if the task is done or is done after the timeout, false otherwise.

        :param timeout: The amount of time to wait for if the task is not already done.
            If empty it will wait until the task is done.
        :type timeout: int, optional

        :return: True if the task is done or if the task gets completed after the
            timeout.
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass
