# cyberiadaml-py Interface Specification

The library has two interfaces over one core: the 1.x interface of the package root, kept for
its users, and the core interface `cyberiadaml_py.core`. The reasons and the data flow are in
`ARCHITECTURE.md`.

## The 1.x Interface

    from cyberiadaml_py import CGMLParser, CGMLBuilder
    from cyberiadaml_py.types.elements import CGMLElements

* `CGMLParser().parse_cgml(graphml: str) -> CGMLElements` - reads a document in the permissive
  mode, standard or Lapki dialect; raises `CGMLParserException` with the fatal findings.
* `CGMLBuilder().build(elements: CGMLElements) -> str` - writes a standard document; raises
  `CGMLBuilderException` when the elements break a MUST rule of the standard.

No other exception type leaves these calls.

### Types

`cyberiadaml_py.types.elements` — pydantic dataclasses, the names and fields of 1.4:

* `CGMLElements` - `state_machines: Dict[str, CGMLStateMachine]` by graph id, `format: str`,
  `keys: DefaultDict[str, List[CGMLKeyNode]]` by `for`, `functions: Dict[str, CGMLFunction]`;
* `CGMLStateMachine` - `name`, `platform`, `standard_version`, `meta: CGMLMeta`, `states`,
  `transitions`, `components`, `notes`, `initial_states`, `finals`, `choices`, `terminates`,
  `shallow_history`, `deep_history`, `unknown_vertexes` (dictionaries by element id);
* `CGMLMeta` - `id` of the metadata node, `values: Dict[str, str]` - all parameters;
* `CGMLState` - `name`, `actions` (behaviour text), `parent` (state id), `bounds`, `color`,
  `unknown_datanodes`;
* `CGMLTransition` - `id`, `source`, `target`, `actions` (behaviour text), `color`, `position`
  (polyline points), `label_position`, `unknown_datanodes`, `pivot`;
* `CGMLComponent` - `id`, `type`, `parameters: Dict[str, str]`;
* `CGMLNote` - `name`, `type` (`formal` | `informal`), `text`, `position`, `parent`,
  `unknown_datanodes`;
* `CGMLBaseVertex` and its kinds `CGMLInitialState`, `CGMLFinal`, `CGMLChoice`,
  `CGMLTerminate`, `CGMLShallowHistory`, `CGMLDeepHistory` - `type`, `data` (name), `position`,
  `parent`;
* `CGMLFunction`, `CGMLInput`, `CGMLOutput`, `CGMLBlock` - the `dFunction` graphs (D-9);
* `Point`, `Rectangle` (`types.common`);
* `CGMLDataNode`, `CGMLKeyNode` (`types.cgml_scheme`) - the `data` items and key
  declarations; the raw tree classes of that module (`CGML`, `CGMLGraph`, `CGMLNode`, …) stay
  importable but are no longer produced.

What 1.5 changes in their content:

| field | 1.4 | 1.5 |
|---|---|---|
| `meta`, `platform`, `standard_version` | the metadata node of the same graph; `platform` required | the document metadata over the machine parameters, on every machine; `platform` optional |
| `transitions` | comment links included | transitions only |
| `notes` | informal comments | all comments except `CGML_META` and components, with their `type` |
| `CGMLNote.position` | `Point`; a comment rect became a point; no geometry rejected | `Point`, `Rectangle` or `None` |
| `components` | name `CGML_COMPONENT`, `id/` in the body | name `CGML_COMPONENT <id>`; the old form read as dialect D-2 |
| `CGMLBaseVertex.data` | always `None` | the vertex name |
| `CGMLTransition.position` | read, never written | read and written |
| `format` | `gFormat` as read | `Cyberiada-GraphML-1.0` |
| `name` of an unnamed machine | `None` | the graph id |
| ids repeated in another machine | read as they are | read as they are; written as `<machine id>::<id>` (nodes), `<id>#<N>` (edges) |
| duplicate edge ids in one machine | one transition lost | `<id>#<N>` for the later ones |
| function graphs | read and written | read and written after the state machines, outside the standard |

### The 1.6 fields

All additive, with defaults; the standard elements of the extension profiles get typed fields:

| type | new fields |
|---|---|
| `CGMLStateMachine` | `formal_name`, `bounds` (the machine `Rectangle`), `links: Dict[str, CGMLLink]`, `entry_points: Dict[str, CGMLEntryPoint]`, `exit_points: Dict[str, CGMLExitPoint]`, `unknown_datanodes` (of the machine graph) |
| `CGMLState` | `submachine` (the id of the referenced machine: a submachine state), `collapsed`, `formal_name`, `region` (the region of the parent it sits in), `regions: List[CGMLRegion]` |
| `CGMLRegion` (new) | `id`, `name`, `formal_name`, `bounds`, `unknown_datanodes` |
| `CGMLBaseVertex` and its kinds | `formal_name`, `color`, `region`, `unknown_datanodes` |
| `CGMLEntryPoint`, `CGMLExitPoint` (new) | vertex kinds; the points of a state or of a submachine state (`parent`), no longer in `unknown_vertexes` |
| `CGMLNote` | `formal_name`, `markup`, `color`, `region` |
| `CGMLComponent` | `unknown_datanodes` (geometry and extension data of the component comment) |
| `CGMLTransition` | `label_position` a `Point` or a `Rectangle`, `source_point`, `target_point` |
| `CGMLLink` (new) | `id`, `source` (a comment), `target` (a node or a transition), `pivot`, `chunk`, `position` (polyline), `source_point`, `target_point`, `unknown_datanodes` |
| `CGMLMeta` | `unknown_datanodes` (the other data of the metadata node, first machine) |

`unknown_datanodes` keeps the extension keys only. The builder still maps standard keys a 1.5
caller left in `unknown_datanodes` (and the `pivot` of a transition: written as a comment link);
the typed fields win. The new texts are kept as written (the 1.x ones stay trimmed).

## The CyberiadaML Interface

    from cyberiadaml_py import cml as CyberiadaML

The interface of the `CyberiadaML` module of libcyberiadamlpp-py (1.0.9) — its classes, enums,
exceptions and dump — over the core, for the programs that read or build documents without
geometry and without the C/C++ libraries (1.7). The tiers, the reading rules, the decisions and
the class table are in `CML.md`. The architecture documents are to follow the binding
(specified, not implemented in this interface; the core reads and writes them):
`open(..., architecture=True)`, `Architecture`, `ArchElement`, `Port`, `Junction`, `Level`,
`Connection`, `check_arch()`, `ArchException`.

## The Core Interface

    from cyberiadaml_py import core

* `core.read(data: str | bytes, *, strict: bool = False, architecture: bool = False) ->
  core.Document` - reads a document. Strict: no dialect repairs, any ERROR finding raises.
  Permissive: dialect repairs, only fatal findings raise. Raises `core.CGMLError`. An
  architecture document (`FORMAT_ARCHITECTURE`) is read only with `architecture`;
  without it the read raises `CGMLError` naming it (`CGML-ARCH-3.1-2`), so a program reading
  state machines never takes one for a machine.
* `core.write(document: core.Document) -> str` - writes a standard document, an architecture
  in its dialect; raises `core.CGMLError` when the result breaks a MUST rule (the writer reads
  its output back in the strict mode), so a draft architecture is not written.
* `core.dump(document: core.Document) -> str` - the canonical dump of the validator
  specification §7.

Constants:

* `FORMAT_STANDARD = "Cyberiada-GraphML-1.0"`, `FORMAT_LAPKI = "Cyberiada-GraphML-Lapki"`,
  `FORMAT_ARCHITECTURE = "Cyberiada-GraphML-Architecture-1.0"`;
* `ERROR`, `WARNING`, `INFO` - the finding severities.

### Errors

* `CGMLError(Exception)` - `findings: list[Finding]`; the message is the first fatal or error
  finding.
* `Finding` - `rule`, `req` (`CGML-<clause>-<n>` or `LAPKI-D<n>`), `layer` (0 for the dialect
  pass, 1-4), `severity`, `message`, `line`, `column`, `path`.

### Model

Dataclasses with the field names of the reference validator (`cgmlval`), so the two stay
comparable. Every element has `id`, `elem` (its source element), `parent`, `line` and
`extensions: list[Extension]`.

* `Document` - `format` (the `gFormat` value after the repairs), `label` (`FORMAT_STANDARD` |
  `FORMAT_LAPKI`), `keys: list[KeyDecl]`, `meta_comment`, `meta_id`, `meta_params:
  list[Param]`, `meta_errors`, `geometry_mode`, `machines: list[StateMachine]`,
  `findings: list[Finding]`, `extension_graphs` (the dialect D-9 graphs), `original_ids` (an id
  given by the dialect pass, D-7f or D-7a, to the id as written); `param(name)`,
  `transition_order()`, `event_propagation()`, `markup_language()`;
* `StateMachine` - `name`, `formal_name`, `geometry: Rect | None`, `marker`, `children`,
  `transitions`, `links`, `params: list[Param]` (dialect D-1 only);
* `Region` - `name`, `formal_name`, `geometry`, `children`;
* `Node` - `name`, `formal_name`, `geometry`, `color`, the base of:
  * `State` - `data` (the behaviour text verbatim), `blocks: list[Block]`, `block_errors`,
    `regions: list[Region]`, `collapsed`;
  * `SubmachineState` - `ref`, `regions` (the one holding the entry/exit points);
  * `Vertex` - `kind` (the `dVertex` value);
  * `Comment` - `kind` (`formal` | `informal`), `body`, `markup`; `component()` returns
    `(id, type, params)` for a `CGML_COMPONENT <id>` comment or `None`;
* `Transition` - `source`, `target`, `data`, `blocks`, `block_errors`, `polyline:
  list[Point]`, `source_point`, `target_point`, `label_geometry: Point | Rect | None`, `color`;
* `CommentLink` - `source`, `target` (node or edge id), `pivot`, `chunk`, `polyline`,
  `source_point`, `target_point`;
* `Block` - `kind` (`entry` | `exit` | `do` | `event`), `trigger`, `param` (`propagate` |
  `block` | `defer`), `guard`, `behaviour` (the lines), `verbatim`;
* `Param` - `name`, `value`, `line`; `KeyDecl` - `id`, `for_kind`, `attr_name`, `attr_type`;
* `Extension` - `key`, `text`, `elem`;
* `Point(x, y)`, `Rect(x, y, width, height)` - floats.

`children` keeps the document order. `write` takes the structure from the containment, not from
the `parent` fields, which `read` fills for navigation.

### The architecture model

The model of the validator specification §9 (cyberiadaml-compat-tests): a document with
`is_architecture` has no machines and one `architecture`:

* `Architecture` - `id` (the root graph), `geometry`, `children` (`Element` | `Level` |
  `Junction` | `Comment`, the document order), `connections`, `links`;
* `Element` - `name` (`dName`, the id of the instance), `records: list[Param]` (the body,
  `type/` first), `geometry: Rect | None`, `color`, `ports: list[Port]`; `record(name)`;
* `Port` - `name`, `geometry: Point | None`; `Junction` - `geometry: Point | None`;
* `Level` - `name`, `records` (`level/`, `time/`), `geometry`, `children`;
* `Connection` - `source`, `target` (a port or a junction id), `records` (`label/`),
  `polyline`, `source_point`, `target_point`, `label_geometry`, `color`.

The records keep the document order and the text, the names no library knows included; the
writer keeps the body text (`data`) as read and writes the records of a model built without
one as `name/ value` chunks. `Document.architecture` is the root graph, `Document.label` is
`FORMAT_ARCHITECTURE`. The
EXT-ARCH rules (`checks_arch.py`, the `CGML-ARCH-*` requirements) run on an architecture only;
the findings are those of any document.
