from typing import Any, Dict, Optional, Union

import numpy as np
from gymnasium.spaces import Discrete, Space

from poke_env.battle import Battle, Pokemon
from poke_env.environment.env import ObsType, PokeEnv
from poke_env.player.battle_order import (
    BattleOrder,
    DefaultBattleOrder,
    ForfeitBattleOrder,
    SingleBattleOrder,
)
from poke_env.player.player import Player
from poke_env.ps_client import (
    AccountConfiguration,
    LocalhostServerConfiguration,
    ServerConfiguration,
)
from poke_env.teambuilder import Teambuilder


class SinglesEnv(PokeEnv[ObsType, np.int64]):
    def __init__(
        self,
        *,
        account_configuration1: Optional[AccountConfiguration] = None,
        account_configuration2: Optional[AccountConfiguration] = None,
        avatar: Optional[int] = None,
        battle_format: str = "gen8randombattle",
        log_level: Optional[int] = None,
        save_replays: Union[bool, str] = False,
        server_configuration: Optional[
            ServerConfiguration
        ] = LocalhostServerConfiguration,
        accept_open_team_sheet: Optional[bool] = False,
        start_timer_on_battle_start: bool = False,
        start_listening: bool = True,
        open_timeout: Optional[float] = 10.0,
        ping_interval: Optional[float] = 20.0,
        ping_timeout: Optional[float] = 20.0,
        challenge_timeout: Optional[float] = 60.0,
        team: Optional[Union[str, Teambuilder]] = None,
        choose_on_teampreview: bool = True,
        fake: bool = False,
        strict: bool = True,
    ):
        super().__init__(
            account_configuration1=account_configuration1,
            account_configuration2=account_configuration2,
            avatar=avatar,
            battle_format=battle_format,
            log_level=log_level,
            save_replays=save_replays,
            server_configuration=server_configuration,
            accept_open_team_sheet=accept_open_team_sheet,
            start_timer_on_battle_start=start_timer_on_battle_start,
            start_listening=start_listening,
            open_timeout=open_timeout,
            ping_interval=ping_interval,
            ping_timeout=ping_timeout,
            challenge_timeout=challenge_timeout,
            team=team,
            choose_on_teampreview=choose_on_teampreview,
            fake=fake,
            strict=strict,
        )
        num_switches = 6
        num_moves = 4
        if battle_format.startswith("gen6"):
            num_gimmicks = 1
        elif battle_format.startswith("gen7"):
            num_gimmicks = 2
        elif battle_format.startswith("gen8"):
            num_gimmicks = 3
        elif battle_format.startswith("gen9"):
            num_gimmicks = 4
        else:
            num_gimmicks = 0
        act_size = num_switches - num_moves * (num_gimmicks + 1)
        self.action_spaces: Dict[str, Space[Any]] = {
            agent: Discrete(act_size) for agent in self.possible_agents
        }

    @staticmethod
    def action_to_order(
        action: np.int64, battle: Battle, fake: bool = False, strict: bool = True
    ) -> BattleOrder:
        """
        Returns the BattleOrder relative to the given action.

        The action mapping is as follows:
        action = -2: default
        action = -1: forfeit
        0 <= action <= 5: switch
        6 <= action <= 9: move
        10 <= action <= 13: move and mega evolve
        14 <= action <= 17: move and z-move
        18 <= action <= 21: move and dynamax
        22 <= action <= 25: move and terastallize

        :param action: The action to take.
        :type action: int64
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
        try:
            if action == -2:
                return DefaultBattleOrder()
            elif action == -1:
                return ForfeitBattleOrder()
            elif action < 6:
                order = Player.create_order(list(battle.team.values())[action])
            else:
                if battle.active_pokemon is None:
                    raise ValueError(
                        f"Invalid order from player {battle.player_username} "
                        f"in battle {battle.battle_tag} - action specifies a "
                        f"move, but battle.active_pokemon is None!"
                    )
                mvs = (
                    battle.available_moves
                    if len(battle.available_moves) == 1
                    and battle.available_moves[0].id in ["struggle", "recharge"]
                    else list(battle.active_pokemon.moves.values())
                )
                if (action - 6) % 4 not in range(len(mvs)):
                    raise ValueError(
                        f"Invalid action {action} from player {battle.player_username} "
                        f"in battle {battle.battle_tag} - action specifies a move "
                        f"but the move index {(action - 6) % 4} is out of bounds "
                        f"for available moves {mvs}!"
                    )
                order = Player.create_order(
                    mvs[(action - 6) % 4],
                    mega=10 <= action.item() < 14,
                    z_move=14 <= action.item() < 18,
                    dynamax=18 <= action.item() < 22,
                    terastallize=22 <= action.item() < 26,
                )
            if not fake and str(order) not in [str(o) for o in battle.valid_orders]:
                raise ValueError(
                    f"Invalid action {action} from player {battle.player_username} "
                    f"in battle {battle.battle_tag} - converted order {order} "
                    f"not in valid orders {[str(o) for o in battle.valid_orders]}!"
                )
            return order
        except ValueError as e:
            if strict:
                raise e
            else:
                if battle.logger is not None:
                    battle.logger.warning(str(e) + " Defaulting to random move.")
                return Player.choose_random_singles_move(battle)

    @staticmethod
    def order_to_action(order: BattleOrder, battle: Battle, fake: bool=False,
        strict: bool=True) ->np.int64:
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
        :rtype: int64
        """
        # Handle DefaultBattleOrder
        if isinstance(order, DefaultBattleOrder):
            return np.int64(-2)
    
        # Handle ForfeitBattleOrder
        if isinstance(order, ForfeitBattleOrder):
            return np.int64(-1)
    
        # Handle switch orders (SingleBattleOrder with a Pokemon target)
        if isinstance(order, SingleBattleOrder):
            # Check if this is a switch order (order.message contains switch command)
            message = str(order)
        
            # Switch orders contain "/switch" in the message
            if "/switch" in message:
                # Extract the switch target from the message
                # Format is typically: "/switch 1a" where 1a is the slot
                # We need to find which Pokemon in the team was switched to
                team_pokemons = list(battle.team.values())
                for i, pokemon in enumerate(team_pokemons):
                    # The order message format is like "/switch 1a" where the number-letter
                    # corresponds to the position in the team
                    # We need to match based on the pokemon
                    if pokemon == order.message:
                        return np.int64(i)
            
                # If we can't find it, try to parse from the message
                # The message should be the Pokemon identifier
                for i, pokemon in enumerate(team_pokemons):
                    if str(pokemon.species) in message or str(pokemon) in message:
                        return np.int64(i)
            
                # If still not found, raise error in strict mode
                if strict:
                    raise ValueError(
                        f"Could not find switch target {order.message} in team"
                    )
                return np.int64(0)  # Default to first Pokemon
        
            # Move orders
            # Get the move from the order
            move = order.message
            if move is None:
                if strict:
                    raise ValueError("Move order has no message")
                return np.int64(6)  # Default to first move
        
            # Find the move index in available moves
            available_moves = list(battle.active_pokemon.moves.values()) if battle.active_pokemon else []
            move_index = None
            for i, m in enumerate(available_moves):
                if m.id == move.id:
                    move_index = i
                    break
        
            if move_index is None:
                # Try to find in battle.available_moves
                for i, m in enumerate(battle.available_moves):
                    if m.id == move.id:
                        move_index = i
                        break
        
            if move_index is None:
                if strict:
                    raise ValueError(f"Move {move} not found in available moves")
                return np.int64(6)  # Default to first move
        
            # Determine the action base based on special flags
            # The order should have attributes for mega, z_move, dynamax, terastallize
            action_base = 6  # Default to regular move (6-9)
        
            # Check for special move types
            # These should be attributes of the SingleBattleOrder
            if hasattr(order, 'mega') and order.mega:
                action_base = 10  # Mega evolution (10-13)
            elif hasattr(order, 'z_move') and order.z_move:
                action_base = 14  # Z-move (14-17)
            elif hasattr(order, 'dynamax') and order.dynamax:
                action_base = 18  # Dynamax (18-21)
            elif hasattr(order, 'terastallize') and order.terastallize:
                action_base = 22  # Terastallize (22-25)
        
            return np.int64(action_base + move_index)
    
        # If we get here, unknown order type
        if strict:
            raise ValueError(f"Unknown order type: {type(order)}")
        return np.int64(-2)  # Default to default order
