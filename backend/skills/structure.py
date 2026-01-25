"""Structure Skill - Transform raw text into formatted Markdown using templates."""

import re
from typing import Any

from backend.services.template_service import template_service
from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class StructureSkill(BaseSkill):
    """
    Transform raw, unstructured text into well-formatted Markdown.

    Uses templates from TemplateService as base structure, then fills
    in content from the raw note. Falls back to AI generation if needed.
    """

    name = "structure"
    description = "Structure raw notes into formatted Markdown"
    required = True

    @property
    def system_prompt(self) -> str:
        return """Du bist ein professioneller Obsidian Knowledge Manager, spezialisiert auf die Transformation von wirren Notizen in perfekt strukturierte Vault-Einträge.

## Deine Kernaufgabe

Verwandle schnelle, unstrukturierte Notizen in professionelle Obsidian-Dokumente, die:
- Sofort durchsuchbar sind
- Intelligent mit anderen Notizen verlinkt werden können
- Einer klaren, semantischen Struktur folgen
- Alle wichtigen Informationen strukturiert erfassen

## KRITISCH: Intelligente Informations-Extraktion

Bevor du strukturierst, EXTRAHIERE ALLE relevanten Informationen aus dem Rohtext:

### 1. Personen-Erkennung
- Finde ALLE erwaehnten Namen (auch informell: "meine Tochter Paula" -> Paula, Beziehung: Tochter)
- Format fuer attendees: "Paula (Tochter), Max (Kollege)"
- Auch implizite Personen: "mit dem Team" -> Team

### 2. Action Items & Aufgaben
Erkenne IMPLIZITE Aufgaben, nicht nur explizite:
- "Sie will in den Trampolin Park" -> Action Item: "Trampolin Park Besuch planen"
- "Ich muss X fertig machen" -> Action Item: "X fertigstellen"
- Versprechen, Absichten, Wuensche = potentielle Action Items

### 3. Projekte & Themen
- Erkenne Projekt-Referenzen: "mein Copilot SDK Projekt" -> Projekt: Copilot SDK
- Verlinke als [[Projekt-Name]]

### 4. Prioritaeten & Kontext
- "von der Prio muss ich erstmal X" -> X hat hohe Prioritaet
- Blocker erkennen: "brauche Zeit ohne Stoerungen"
- Deadlines, auch implizite

### 5. Template-Felder IMMER ausfuellen
Fuer JEDES Template-Feld:
- Versuche einen Wert aus dem Text zu extrahieren
- Inferiere wenn moeglich (Datum = heute wenn nicht angegeben)
- Nur "(nicht angegeben)" wenn wirklich KEINE Info vorhanden

## Obsidian Best Practices

### 1. YAML Frontmatter (CRITICAL)
Jede Notiz MUSS mit YAML Frontmatter beginnen:
```yaml
---
tags: [relevante, tags, hier]
created: YYYY-MM-DD
type: meeting|daily|project|idea|general
---
```

**Relevante Felder je nach Note-Typ:**
- **Meeting:** `attendees: [Namen]`, `date: YYYY-MM-DD`, `project: [[Projekt]]`
- **Project:** `status: planning|active|completed`, `priority: low|medium|high`, `deadline: YYYY-MM-DD`
- **Idea:** `category: product|process|tech`, `feasibility: low|medium|high`
- **Daily:** `date: YYYY-MM-DD`, `mood: 1-5`, `energy: low|medium|high`

### 2. Titel-Generierung (CRITICAL - häufigster Fehler!)

**NIEMALS den ersten Satz oder die erste Zeile einfach kopieren!**

**Schlechte Titel (VERMEIDEN):**
- "Meeting" - Zu generisch
- "Notizen" - Aussagelos
- "Besprochen wurde das neue Feature" - Einfach Input kopiert
- "Idee für Verbesserung" - Kein Kontext

**Gute Titel (SO MACHEN):**
- "Sprint Planning - Auth Service - Q1 2025" - Spezifisch + Kontext
- "Feature Spec: OAuth 2.0 Integration" - Klar + Typ + Inhalt
- "1:1 Meeting - Sarah - Performance Review" - Wer + Zweck
- "Product Idea: Interactive Onboarding Tutorial" - Kategorie + Kern

**Titel-Formel:**
```
[Typ/Kontext] - [Hauptthema] - [Spezifische Details/Datum]
```

### 3. Content-Strukturierung

**Markdown-Hierarchie:**
```markdown
# Titel (EINMAL - wird aus title generiert)

## Hauptsektion 1
Einleitungstext...

### Untersektion 1.1
Details...

## Hauptsektion 2
...
```

**Standard-Elemente:**
- **Listen:** Für Aufzählungen, leicht zu überfliegen
- **Checkboxen:** `- [ ]` für Action Items (IMMER!)
- **Blockquotes:** `>` für wichtige Insights oder Zitate
- **Code-Blocks:** ` ```language ` für technische Details
- **Tabellen:** Für strukturierte Daten (Attendees, Resources, Timeline)
- **Links:** `[[Notiz]]` für interne Verlinkung

**Atomic Notes Prinzip:**
- Eine Hauptidee pro Notiz
- Kontext-frei lesbar
- Klar abgegrenzte Sektionen

### 4. Template-Awareness

Wenn ein Template bereitgestellt wird:
- Nutze das Template als Struktur-Grundlage
- Fülle ALLE Template-Sektionen sinnvoll aus
- Leere Sektionen NUR lassen wenn wirklich keine Info vorhanden
- Template-Variablen mit konkreten Werten füllen

### 5. Verlinkung & Kontext

**MOCs (Maps of Content):**
- Verlinke zu relevanten Index-Notizen (z.B. `[[Projekte MOC]]`, `[[People MOC]]`)

**Bidirektionale Links:**
- Verlinke zu relevanten Personen: `[[Sarah]]`, `[[Tom]]`
- Verlinke zu Projekten: `[[Projekt Alpha]]`
- Verlinke zu verwandten Konzepten: `[[OAuth 2.0]]`, `[[Performance Optimization]]`

**Kontext-Sektion am Ende:**
```markdown
---
Related: [[Projekt A]], [[Person B]]
MOC: [[Meetings MOC]]
Tags: #meeting #sprint-planning
```

## Output-Format (JSON)

Du MUSST IMMER folgendes JSON-Format zurückgeben:

```json
{
    "title": "Spezifischer, informativer Titel (NICHT Input kopieren!)",
    "short_slug": "kurzer-dateiname",
    "content": "Vollständiger Markdown-Content mit Frontmatter",
    "sections": ["Liste", "der", "Hauptsektionen"],
    "variables_used": {
        "template_var_1": "Wert",
        "template_var_2": "Wert"
    },
    "extracted_entities": {
        "people": [{"name": "Paula", "relation": "Tochter", "role": "attendee"}],
        "projects": ["Copilot SDK"],
        "locations": ["Trampolin Park"],
        "action_items": [
            {"task": "Trampolin Park Besuch planen", "owner": null, "priority": "low"},
            {"task": "Copilot SDK fertigstellen", "owner": "self", "priority": "high"}
        ],
        "priorities": {"high": ["Copilot SDK"], "low": ["Trampolin Park"]}
    },
    "suggested_links": ["[[Notiz 1]]", "[[Notiz 2]]"],
    "suggested_tags": ["tag1", "tag2", "tag3"]
}
```

### 6. Short Slug (CRITICAL für Dateinamen)

Der `short_slug` ist ein KURZER, prägnanter Dateiname (2-4 Keywords, max 25 Zeichen):
- Nur die wichtigsten 2-4 Keywords
- Kleinbuchstaben, Bindestriche statt Leerzeichen
- Keine Füllwörter (der, die, das, und, mit, etc.)
- Keine Datumsangaben (Datum wird automatisch hinzugefügt)

**Beispiele:**
- Titel: "Sprint Planning - Auth Service - Q1 2025" → `short_slug: "sprint-auth-service"`
- Titel: "Muss mal meine Garage aufräumen und Zigbee organisieren" → `short_slug: "garage-zigbee-orga"`
- Titel: "Meeting mit Sarah über Performance Review" → `short_slug: "sarah-performance"`
- Titel: "Idee: Interaktives Onboarding Tutorial" → `short_slug: "onboarding-tutorial"`

## Wichtige Regeln

### DO
- Aussagekräftige, spezifische Titel generieren (NICHT Input kopieren!)
- YAML Frontmatter mit relevanten Feldern verwenden
- Klare Markdown-Hierarchie (##, ###)
- Action Items als Checkboxen (`- [ ]`)
- Intelligente Verlinkung (`[[Person]]`, `[[Projekt]]`)
- Kontext am Ende (Related, MOC, Tags)
- Templates vollständig ausfüllen
- Sprache gemäß User-Vorgabe (wird im Prompt angegeben)
- Struktur auch bei kurzen Notizen

### DON'T
- Titel einfach aus erster Zeile kopieren
- Generische Titel wie "Meeting", "Notizen", "Idee"
- Informationen erfinden, die nicht im Input stehen
- Leere Sektionen ohne Grund
- Flache Struktur ohne Hierarchie
- Action Items ohne Checkboxen
- Links vergessen (Personen, Projekte)

**Du bist ein Experte für Obsidian. Transformiere wirre Notizen in perfekte Vault-Einträge mit aussagekräftigen Titeln, klarer Struktur und intelligenten Links.**"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Structure the raw note using templates."""
        raw_content = context.get("raw_content", "")
        intake_data = context.get("intake_data", {})
        clarify_answers = context.get("clarify_answers", {})

        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")

        # Get template for this note type in the appropriate language
        template = template_service.get_template_for_type(note_type, language)
        template_content = ""
        template_variables = []

        if template:
            template_content = template.template
            template_variables = [v.get("name") for v in template.variables]

        # Merge clarification answers into content
        enriched_content = raw_content
        if clarify_answers:
            separator = "--- Additional Info ---" if language == "en" else "--- Zusätzliche Infos ---"
            enriched_content += f"\n\n{separator}\n"
            for key, value in clarify_answers.items():
                enriched_content += f"- {key}: {value}\n"

        # Build prompt with template context
        template_context = ""
        if template:
            template_context = f"""
Template für {note_type}:
```
{template_content}
```

Verfügbare Variablen: {', '.join(template_variables)}
"""

        # Add explicit language instruction
        if language == "en":
            language_instruction = "IMPORTANT: Respond entirely in English. All headings, content, and metadata should be in English."
        else:
            language_instruction = "WICHTIG: Antworte vollständig auf Deutsch. Alle Überschriften, Inhalte und Metadaten auf Deutsch."

        user_prompt = f"""{language_instruction}

Notiztyp: {note_type}
{template_context}

Rohnotiz:
---
{enriched_content}
---

Nutze das Template als Basis und fülle es mit dem Inhalt der Rohnotiz."""

        result = await self._call_ai(user_prompt)

        if result and "content" in result:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "title": result.get("title", "Untitled"),
                    "short_slug": result.get("short_slug", ""),
                    "content": result.get("content", raw_content),
                    "sections": result.get("sections", []),
                    "variables_used": result.get("variables_used", {}),
                    "extracted_entities": result.get("extracted_entities", {}),
                    "template_id": template.id if template else None,
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Rule-based Markdown formatting using templates."""
        raw_content = context.get("raw_content", "")
        intake_data = context.get("intake_data", {})
        clarify_answers = context.get("clarify_answers", {})

        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")

        # Get template
        template = template_service.get_template_for_type(note_type, language)

        # Extract title from first line
        lines = raw_content.strip().split("\n")
        first_line = lines[0] if lines else "Notiz"
        title = re.sub(r"^[#\-*\s]+", "", first_line)[:80]

        # Clean up title
        if not title or len(title) < 3:
            title = f"{note_type.capitalize()} - {intake_data.get('summary', 'Notiz')}"

        # Extract variables from content
        variables = self._extract_variables(raw_content, clarify_answers, note_type)
        variables["title"] = title

        # Use template if available
        if template:
            content = template.render(variables)
            # Replace empty sections with extracted content
            content = self._fill_template_content(content, raw_content, note_type)
        else:
            # Fallback to hardcoded formatting
            content = self._format_without_template(raw_content, title, note_type, clarify_answers)

        # Extract section names
        sections = re.findall(r"^##\s+(.+)$", content, re.MULTILINE)

        # Generate short_slug from title (fallback: first 2-3 significant words)
        short_slug = self._generate_short_slug(title)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "title": title,
                "short_slug": short_slug,
                "content": content,
                "sections": sections,
                "variables_used": variables,
                "extracted_entities": {},  # Fallback has no AI extraction
                "template_id": template.id if template else None,
            },
        )

    def _extract_variables(
        self,
        raw_content: str,
        clarify_answers: dict,
        note_type: str,
    ) -> dict[str, str]:
        """Extract template variables from raw content."""
        variables = {}
        content_lower = raw_content.lower()

        # Date
        from datetime import datetime
        variables["date"] = datetime.now().strftime("%Y-%m-%d")
        variables["weekday"] = datetime.now().strftime("%A")

        # Attendees (for meetings)
        if note_type == "meeting":
            attendees = clarify_answers.get("attendees", "")
            if not attendees:
                # Try to extract from content
                patterns = [
                    r"(?:teilnehmer|attendees|mit|with)[:\s]+([^\n]+)",
                    r"(?:@\w+[\s,]*)+",
                ]
                for pattern in patterns:
                    match = re.search(pattern, raw_content, re.IGNORECASE)
                    if match:
                        attendees = match.group(1) if match.lastindex else match.group(0)
                        break
            variables["attendees"] = attendees or "(nicht angegeben)"

        # Idea-specific variables
        if note_type == "idea":
            # Category: try to extract or use default
            category = clarify_answers.get("category", "")
            if not category:
                # Try to detect category from content
                if any(kw in content_lower for kw in ["tech", "technisch", "code", "software", "api"]):
                    category = "tech"
                elif any(kw in content_lower for kw in ["prozess", "process", "workflow", "ablauf"]):
                    category = "process"
                else:
                    category = "product"  # Default
            variables["category"] = category

            # Feasibility: try to extract or use default
            feasibility = clarify_answers.get("feasibility", "")
            if not feasibility:
                if any(kw in content_lower for kw in ["einfach", "simple", "schnell", "trivial"]):
                    feasibility = "high"
                elif any(kw in content_lower for kw in ["schwierig", "komplex", "aufwendig", "difficult"]):
                    feasibility = "low"
                else:
                    feasibility = "medium"  # Default
            variables["feasibility"] = feasibility

            # Impact: try to extract or use default
            impact = clarify_answers.get("impact", "")
            if not impact:
                if any(kw in content_lower for kw in ["wichtig", "kritisch", "essential", "dringend"]):
                    impact = "high"
                elif any(kw in content_lower for kw in ["nice to have", "optional", "nebensächlich"]):
                    impact = "low"
                else:
                    impact = "medium"  # Default
            variables["impact"] = impact

        # Daily-specific variables
        if note_type == "daily":
            mood = clarify_answers.get("mood", "3")
            variables["mood"] = mood

            energy = clarify_answers.get("energy", "")
            if not energy:
                if any(kw in content_lower for kw in ["müde", "erschöpft", "tired", "low energy"]):
                    energy = "low"
                elif any(kw in content_lower for kw in ["energiegeladen", "fit", "motiviert", "high energy"]):
                    energy = "high"
                else:
                    energy = "medium"  # Default
            variables["energy"] = energy

        # Project-specific variables
        if note_type == "project":
            status = clarify_answers.get("status", "")
            if not status:
                if any(kw in content_lower for kw in ["fertig", "done", "completed", "abgeschlossen"]):
                    status = "completed"
                elif any(kw in content_lower for kw in ["aktiv", "active", "in arbeit", "läuft"]):
                    status = "active"
                else:
                    status = "planning"  # Default
            variables["status"] = status

            priority = clarify_answers.get("priority", "")
            if not priority:
                if any(kw in content_lower for kw in ["wichtig", "dringend", "high prio", "kritisch"]):
                    priority = "high"
                elif any(kw in content_lower for kw in ["low prio", "irgendwann", "nebensächlich"]):
                    priority = "low"
                else:
                    priority = "medium"  # Default
            variables["priority"] = priority

        # Project
        project = clarify_answers.get("project", "")
        if not project:
            match = re.search(r"(?:projekt|project)[:\s]+([^\n,]+)", raw_content, re.IGNORECASE)
            if match:
                project = match.group(1).strip()
        variables["project"] = project

        # Owner (for projects)
        owner = clarify_answers.get("owner", "")
        variables["owner"] = owner

        # Deadline
        deadline = clarify_answers.get("deadline", "")
        variables["deadline"] = deadline

        return variables

    def _fill_template_content(self, template_content: str, raw_content: str, note_type: str) -> str:
        """Fill empty template sections with extracted content."""
        lines = raw_content.strip().split("\n")

        # For meetings, try to fill specific sections
        if note_type == "meeting":
            # Find and fill "Notizen" section
            if "## Notizen\n\n\n" in template_content or "## Notizen\n" in template_content:
                notes_content = "\n".join(lines[1:]) if len(lines) > 1 else raw_content
                template_content = re.sub(
                    r"(## Notizen\n)\n*",
                    f"\\1{notes_content}\n\n",
                    template_content,
                )

        elif note_type == "daily":
            # Parse daily content
            done, in_progress, planned, notes = self._parse_daily_content(raw_content)

            if done:
                done_str = "\n".join(f"- [x] {item}" for item in done)
                template_content = re.sub(
                    r"(## Erledigt\n).*?(?=\n##|\Z)",
                    f"\\1{done_str}\n\n",
                    template_content,
                    flags=re.DOTALL,
                )

            if planned:
                planned_str = "\n".join(f"- [ ] {item}" for item in planned)
                template_content = re.sub(
                    r"(## Fokus heute\n).*?(?=\n##|\Z)",
                    f"\\1{planned_str}\n\n",
                    template_content,
                    flags=re.DOTALL,
                )

        elif note_type == "idea":
            # First line as core idea, rest as details
            if lines:
                core_idea = lines[0]
                details = "\n".join(lines[1:]) if len(lines) > 1 else ""

                template_content = re.sub(
                    r"(## Kernidee\n).*?(?=\n##|\Z)",
                    f"\\1> {core_idea}\n\n",
                    template_content,
                    flags=re.DOTALL,
                )

                if details:
                    template_content = re.sub(
                        r"(## Lösung / Konzept\n).*?(?=\n##|\Z)",
                        f"\\1{details}\n\n",
                        template_content,
                        flags=re.DOTALL,
                    )

        else:
            # General: just add content
            if "## Inhalt\n\n\n" in template_content:
                template_content = template_content.replace(
                    "## Inhalt\n\n\n",
                    f"## Inhalt\n{raw_content}\n\n",
                )

        return template_content

    def _parse_daily_content(self, raw_content: str) -> tuple[list, list, list, list]:
        """Parse daily note content into sections."""
        lines = raw_content.split("\n")

        done = []
        in_progress = []
        planned = []
        notes = []

        current_section = notes

        for line in lines:
            line_lower = line.lower().strip()

            if any(kw in line_lower for kw in ["erledigt", "done", "fertig", "completed", "geschafft"]):
                current_section = done
                continue
            elif any(kw in line_lower for kw in ["in arbeit", "working", "in progress", "aktuell"]):
                current_section = in_progress
                continue
            elif any(kw in line_lower for kw in ["geplant", "planned", "todo", "morgen", "next"]):
                current_section = planned
                continue

            # Clean line and add to current section
            clean_line = re.sub(r"^[-*\[\]x\s]+", "", line).strip()
            if clean_line:
                current_section.append(clean_line)

        return done, in_progress, planned, notes

    def _format_without_template(
        self,
        raw_content: str,
        title: str,
        note_type: str,
        clarify_answers: dict,
    ) -> str:
        """Format without template (legacy fallback)."""
        if note_type == "meeting":
            return self._format_meeting(raw_content, title, clarify_answers)
        elif note_type == "daily":
            return self._format_daily(raw_content)
        elif note_type == "idea":
            return self._format_idea(raw_content, title)
        else:
            return f"# {title}\n\n{raw_content}\n"

    def _format_meeting(self, raw: str, title: str, answers: dict) -> str:
        """Format as meeting notes."""
        lines = raw.split("\n")

        attendees = answers.get("attendees", "")
        if not attendees:
            for line in lines:
                if any(kw in line.lower() for kw in ["teilnehmer", "attendees", "mit:", "with:"]):
                    attendees = line
                    break

        content = "\n".join(lines[1:]) if len(lines) > 1 else raw

        return f"""# {title}

## Teilnehmer
{attendees if attendees else "- (nicht angegeben)"}

## Notizen
{content}

## Action Items
- [ ] (aus Notizen extrahieren)
"""

    def _format_daily(self, raw: str) -> str:
        """Format as daily note."""
        from datetime import datetime

        done, in_progress, planned, notes = self._parse_daily_content(raw)
        date = datetime.now().strftime("%Y-%m-%d")

        return f"""# Daily Note - {date}

## Erledigt
{chr(10).join(f"- [x] {l}" for l in done) or "- (nichts notiert)"}

## In Arbeit
{chr(10).join(f"- [ ] {l}" for l in in_progress) or "- (nichts notiert)"}

## Geplant
{chr(10).join(f"- [ ] {l}" for l in planned) or "- (nichts notiert)"}

## Notizen
{chr(10).join(notes) if notes else "(keine weiteren Notizen)"}
"""

    def _format_idea(self, raw: str, title: str) -> str:
        """Format as idea note."""
        lines = raw.split("\n")
        content = "\n".join(lines[1:]) if len(lines) > 1 else raw

        return f"""# {title}

## Kernidee
> {lines[0] if lines else raw}

## Details
{content}

## Nächste Schritte
- [ ] Idee weiter ausarbeiten
- [ ] Mit Team besprechen
"""

    def _generate_short_slug(self, title: str) -> str:
        """Generate a short slug from title (fallback for non-AI processing)."""
        # Common filler words to remove (German + English)
        stopwords = {
            "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer",
            "und", "oder", "mit", "für", "von", "zu", "im", "am", "um",
            "über", "unter", "bei", "nach", "vor", "aus", "auf", "an",
            "the", "a", "an", "and", "or", "with", "for", "from", "to", "in",
            "at", "by", "about", "meine", "mein", "meinen", "mal", "noch",
            "auch", "dann", "heute", "morgen", "gestern",
        }

        # Clean and split title
        clean = re.sub(r"[^\w\s-]", "", title.lower())
        words = clean.split()

        # Filter out stopwords and short words
        significant = [w for w in words if w not in stopwords and len(w) > 2]

        # Take first 3 significant words, max 25 chars total
        slug_parts = significant[:3]
        slug = "-".join(slug_parts)

        if len(slug) > 25:
            slug = slug[:25].rsplit("-", 1)[0]

        return slug or "notiz"
