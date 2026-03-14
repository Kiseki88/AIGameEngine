# gameEngine/world.py
from dataclasses import dataclass, field
from typing import List, Dict, Any
from dataMod.llm_client import LlamaCppClient


@dataclass
class Adventurer:
    name: str
    race: str
    class_name: str
    backstory: str
    stats: Dict[str, int]          # strength, agility, magic, etc.
    inventory: List[str] = field(default_factory=list)


@dataclass
class World:
    name: str
    genre: str
    description: str
    key_locations: List[str]
    main_threat: str
    rules: Dict[str, str]          # dynamic core mechanics


class WorldGenerator:
    def __init__(self, llm: LlamaCppClient):
        self.llm = llm

    def generate_new_world(self, theme: str = "fantasy") -> World:
        prompt = f"""
You are a world-building master. Create a completely original {theme} world.
Respond ONLY with valid JSON using this exact structure:

{{
  "name": "World Name",
  "genre": "{theme}",
  "description": "One paragraph vivid description",
  "key_locations": ["Location1", "Location2", "..."],
  "main_threat": "The big bad or central conflict",
  "rules": {{
    "magic_system": "...",
    "combat_style": "...",
    "economy": "..."
  }}
}}
"""

        response = self.llm.complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.85,
            max_tokens=800
        )
        # Safe JSON extraction
        import json, re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        data = json.loads(json_match.group(0)) if json_match else {}
        
        return World(**data)

    def generate_adventurer(self, world: World) -> Adventurer:
        prompt = f"""
World: {world.name} — {world.description}

Create a unique adventurer for this world.
Respond ONLY with valid JSON:

{{
  "name": "Cool Name",
  "race": "Race",
  "class_name": "Class",
  "backstory": "One paragraph backstory",
  "stats": {{"strength": 8, "agility": 12, "magic": 15, "wisdom": 10}},
  "inventory": ["item1", "item2"]
}}
"""

        response = self.llm.complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.9,
            max_tokens=600
        )
        import json, re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        data = json.loads(json_match.group(0)) if json_match else {}
        
        return Adventurer(**data)