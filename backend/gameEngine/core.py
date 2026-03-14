# gameEngine/core.py
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import json
import re

# ────────────────────────────────────────────────
#   Domain models (should be here or in separate file)
# ────────────────────────────────────────────────

@dataclass
class World:
    name: str
    genre: str
    description: str
    key_locations: List[str]
    main_threat: str
    rules: Dict[str, str]

@dataclass
class Adventurer:
    name: str
    race: str
    class_name: str
    backstory: str
    stats: Dict[str, int]
    inventory: List[str] = field(default_factory=list)

@dataclass
class GameState:
    world: World
    player: Adventurer
    current_location: str
    inventory: List[str]
    active_quests: List[Dict[str, Any]] = field(default_factory=list)
    turn: int = 0
    history: List[Dict[str, str]] = field(default_factory=list)

# ────────────────────────────────────────────────
#   Main Game Engine class
# ────────────────────────────────────────────────

class GameEngine:
    def __init__(
        self,
        llm_client,  # type: LlamaCppClient
        initial_state: Optional[GameState] = None,
        system_prompt: str = (
            "You are a creative, consistent game master for a fantasy text adventure. "
            "Be descriptive, fair, and immersive. Advance the story naturally."
        )
    ):
        from dataMod.llm_client import LlamaCppClient  # late import - helps avoid cycles
        if not isinstance(llm_client, LlamaCppClient):
            raise TypeError("llm_client must be LlamaCppClient instance")

        self.llm = llm_client
        self.state = initial_state
        self.system_prompt = system_prompt

    def new_game(self, theme: str = "fantasy") -> Dict:
        """Generate new world + adventurer"""
        from .world import WorldGenerator

        generator = WorldGenerator(self.llm)

        world = generator.generate_new_world(theme)
        player = generator.generate_adventurer(world)

        self.state = GameState(
            world=world,
            player=player,
            current_location=world.key_locations[0] if world.key_locations else "Unknown Place",
            inventory=player.inventory.copy()
        )

        return {
            "type": "new_game",
            "world": world.__dict__,
            "player": player.__dict__,
            "starting_location": self.state.current_location,
            "message": f"You awaken in {self.state.current_location}...\n\n{world.description}"
        }

    def process_action(self, action: str) -> Dict:
        if not self.state:
            return {"error": "No game started"}

        self.state.turn += 1

        prompt = f"""\
You are the Game Master of this living AI world. Be immersive, descriptive, and consistent.

World: {self.state.world.name} ({self.state.world.genre})
Player: {self.state.player.name} the {self.state.player.race} {self.state.player.class_name}
Location: {self.state.current_location}
Inventory: {', '.join(self.state.inventory)}
Active quests: {len(self.state.active_quests)}

Recent history:
{chr(10).join([f"{m['role'].title()}: {m['content'][:180]}" for m in self.state.history[-6:]])}

Player action: "{action}"

Respond **ONLY** with valid JSON using this exact structure:

{{
  "narration": "Vivid 2–5 sentence description of what happens. Include consequences, dialogue, sensory details.",
  "state_delta": {{
    "new_location": "New place name or null",
    "inventory_add": ["item"] or [],
    "inventory_remove": ["item"] or [],
    "new_quest": {{"title": "...", "description": "..."}} or null,
    "event": "combat / discovery / dialogue / etc or null"
  }},
  "choices": [
    "Option 1 – short clear phrase",
    "Option 2",
    "Option 3"
  ]   // 2–4 choices when there is a clear decision point; [] when free-form is better
}}
"""

        response_text = self.llm.complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.78,
            max_tokens=850
        )

        # Extract JSON
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        try:
            data = json.loads(json_match.group(0)) if json_match else {}
        except Exception:
            data = {
                "narration": response_text[:500] + "… (parse error)",
                "state_delta": {},
                "choices": []
            }

        delta = data.get("state_delta", {})

        # Apply deltas
        if delta.get("new_location"):
            self.state.current_location = delta["new_location"]
        if delta.get("inventory_add"):
            self.state.inventory.extend(delta["inventory_add"])
        if delta.get("inventory_remove"):
            for item in delta["inventory_remove"]:
                if item in self.state.inventory:
                    self.state.inventory.remove(item)
        if delta.get("new_quest"):
            self.state.active_quests.append(delta["new_quest"])

        # History
        self.state.history.append({"role": "user", "content": action})
        self.state.history.append({"role": "assistant", "content": data["narration"]})
        self.state.history = self.state.history[-20:]

        # Return everything frontend might need
        return {
            "type": "turn_result",
            "narration": data["narration"],
            "choices": data.get("choices", []),
            "state_delta": delta,
            "world": self.state.world.__dict__,
            "player": self.state.player.__dict__,
            "current_state": {
                "location": self.state.current_location,
                "inventory": self.state.inventory[:],
                "quests": self.state.active_quests[:]
            }
        }