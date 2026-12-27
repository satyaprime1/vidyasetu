"""Lightweight educational Concept Knowledge Graph with cycle prevention and traversal."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any

VALID_RELATIONS = {
    "prerequisite_of",
    "depends_on",
    "related_to",
    "applied_in",
    "confused_with",
}


@dataclass
class ConceptNode:
    """Represents a curriculum concept traceable to a lesson."""

    concept_id: str
    name: str
    subject: str
    lesson_id: str | None = None
    section_id: str | None = None
    complexity: str = "medium"  # low | medium | high


class ConceptGraph:
    """Directed educational concept graph preventing circular prerequisites."""

    def __init__(self) -> None:
        self.nodes: dict[str, ConceptNode] = {}
        self.edges: list[dict[str, str]] = []
        self._prereqs: dict[str, set[str]] = {}  # concept -> set of prerequisite concept_ids
        self._dependents: dict[str, set[str]] = {}  # concept -> set of downstream concept_ids

    def add_concept(self, node: ConceptNode) -> None:
        self.nodes[node.concept_id] = node
        self._prereqs.setdefault(node.concept_id, set())
        self._dependents.setdefault(node.concept_id, set())

    def _has_path(self, start: str, target: str) -> bool:
        visited: set[str] = set()
        queue = deque([start])
        while queue:
            curr = queue.popleft()
            if curr == target:
                return True
            if curr in visited:
                continue
            visited.add(curr)
            for nxt in self._dependents.get(curr, set()):
                queue.append(nxt)
        return False

    def add_relationship(self, source_id: str, relation: str, target_id: str) -> None:
        """Add a typed relationship, rejecting circular prerequisite chains."""

        if source_id not in self.nodes or target_id not in self.nodes:
            raise ValueError(f"Both '{source_id}' and '{target_id}' must exist in the graph.")
        if relation not in VALID_RELATIONS:
            raise ValueError(f"Unsupported relation '{relation}'.")
        if source_id == target_id:
            raise ValueError("Self-referential concept relationships are not allowed.")

        if relation == "prerequisite_of":
            # Adding source -> target means target depends on source; cycle if target already reaches source
            if self._has_path(target_id, source_id):
                raise ValueError(
                    f"Circular prerequisite detected: '{source_id}' cannot be prerequisite of '{target_id}'."
                )
            self._prereqs[target_id].add(source_id)
            self._dependents[source_id].add(target_id)
        elif relation == "depends_on":
            if self._has_path(source_id, target_id):
                raise ValueError(
                    f"Circular prerequisite detected: '{source_id}' cannot depend on '{target_id}'."
                )
            self._prereqs[source_id].add(target_id)
            self._dependents[target_id].add(source_id)

        self.edges.append({"source": source_id, "relation": relation, "target": target_id})

    def get_prerequisites(self, concept_id: str) -> list[str]:
        return sorted(self._prereqs.get(concept_id, set()))

    def get_dependents(self, concept_id: str) -> list[str]:
        return sorted(self._dependents.get(concept_id, set()))

    def get_confused_with(self, concept_id: str) -> list[str]:
        confused: list[str] = []
        for e in self.edges:
            if e["relation"] == "confused_with":
                if e["source"] == concept_id:
                    confused.append(e["target"])
                elif e["target"] == concept_id:
                    confused.append(e["source"])
        return sorted(set(confused))

    def get_learning_sequence(self, target_concept: str) -> list[str]:
        """Return prerequisite-ordered sequence ending at target_concept."""

        if target_concept not in self.nodes:
            raise ValueError(f"Unknown concept '{target_concept}'.")

        visited: set[str] = set()
        order: list[str] = []

        def _dfs(cid: str) -> None:
            if cid in visited:
                return
            visited.add(cid)
            for pre in sorted(self._prereqs.get(cid, set())):
                _dfs(pre)
            order.append(cid)

        _dfs(target_concept)
        return order

    def find_missing_prerequisites(
        self,
        target_concept: str,
        mastered_concepts: set[str] | list[str],
    ) -> list[str]:
        """Identify prerequisite concepts not yet mastered before target_concept."""

        mastered = set(mastered_concepts)
        seq = self.get_learning_sequence(target_concept)
        return [cid for cid in seq if cid != target_concept and cid not in mastered]


def build_class8_curriculum_graph() -> ConceptGraph:
    """Build the default Class 8 Science & Math Concept Knowledge Graph."""

    g = ConceptGraph()
    concepts = [
        # Electricity cluster
        ConceptNode("Electric Charge", "Electric Charge", "Science", "PHY_ELEC", "sec-1", "low"),
        ConceptNode("Electric Current", "Electric Current", "Science", "PHY_ELEC", "sec-2", "medium"),
        ConceptNode("Voltage", "Voltage", "Science", "PHY_ELEC", "sec-3", "medium"),
        ConceptNode("Resistance", "Resistance", "Science", "PHY_ELEC", "sec-4", "high"),
        # Force & Pressure cluster
        ConceptNode("Force", "Force", "Science", "PHY001", "sec-1", "low"),
        ConceptNode("Friction", "Friction", "Science", "PHY001", "sec-2", "medium"),
        ConceptNode("Force and Pressure", "Force and Pressure", "Science", "PHY001", "sec-1", "medium"),
        # Biology cluster
        ConceptNode("Cell Structure", "Cell Structure", "Science", "BIO001", "sec-1", "low"),
        ConceptNode("Chloroplast", "Chloroplast", "Science", "BIO001", "sec-2", "medium"),
        ConceptNode("Photosynthesis", "Photosynthesis", "Science", "BIO001", "sec-2", "medium"),
        # Math cluster
        ConceptNode("Fractions", "Fractions", "Mathematics", "MATH01", "sec-2", "low"),
        ConceptNode("Linear Equations", "Linear Equations", "Mathematics", "MATH01", "sec-1", "medium"),
    ]
    for c in concepts:
        g.add_concept(c)

    # Prerequisites
    g.add_relationship("Electric Charge", "prerequisite_of", "Electric Current")
    g.add_relationship("Electric Current", "prerequisite_of", "Voltage")
    g.add_relationship("Voltage", "prerequisite_of", "Resistance")
    g.add_relationship("Electric Current", "confused_with", "Voltage")

    g.add_relationship("Force", "prerequisite_of", "Friction")
    g.add_relationship("Force", "prerequisite_of", "Force and Pressure")
    g.add_relationship("Cell Structure", "prerequisite_of", "Chloroplast")
    g.add_relationship("Chloroplast", "prerequisite_of", "Photosynthesis")
    g.add_relationship("Fractions", "prerequisite_of", "Linear Equations")

    return g


def extract_concepts_from_lessons(
    lessons: list[dict[str, Any]],
    graph: ConceptGraph | None = None,
) -> ConceptGraph:
    """Extract traceable ConceptNodes from downloaded lesson sections and quizzes."""

    target = graph if graph is not None else ConceptGraph()
    for lesson in lessons or []:
        if not isinstance(lesson, dict) or not lesson.get("id"):
            continue
        lid = str(lesson["id"]).strip()
        subject = str(lesson.get("subject") or "General").strip()

        sections = lesson.get("content", {}).get("sections", []) if isinstance(lesson.get("content"), dict) else []
        for sec in sections:
            if not isinstance(sec, dict):
                continue
            name = str(sec.get("heading_en") or sec.get("heading_te") or "").strip()
            sec_id = str(sec.get("section_id") or "").strip() or None
            if name and name not in target.nodes:
                target.add_concept(
                    ConceptNode(
                        concept_id=name,
                        name=name,
                        subject=subject,
                        lesson_id=lid,
                        section_id=sec_id,
                    )
                )

        for q in lesson.get("quiz") or []:
            if not isinstance(q, dict):
                continue
            topic = str(q.get("topic") or "").strip()
            if topic and topic not in target.nodes:
                target.add_concept(
                    ConceptNode(
                        concept_id=topic,
                        name=topic,
                        subject=subject,
                        lesson_id=lid,
                    )
                )
    return target
