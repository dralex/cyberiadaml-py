# -----------------------------------------------------------------------------
# The Cyberiada State Machine Python 3 Library
#
# The EXT-ARCH rules: the architecture documents
#
# Copyright (C) 2026 Alexey Fedoseev <aleksey@fedoseev.net>
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License as published by the Free Software Foundation; either
# version 3 of the License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program. If not, see https://www.gnu.org/licenses/
#
# -----------------------------------------------------------------------------
"""The EXT-ARCH rules: the architecture documents."""
import re

from .findings import ERROR, WARNING
from .model import (META_NAME, Comment, Connection, Element, Junction,
                    Level, Point, Port, Rect, Vertex, iter_arch_nodes)
from .rules import declare, rule

# The rules apply to an architecture only (VALIDATOR-SPEC 9): the model
# recognises the gFormat value (Document.is_architecture), the rules return
# at once otherwise.
declare('arch-format', 'CGML-ARCH-3.1-1', 3, ERROR,
        'the gFormat value selects the EXT-ARCH rules',
        note='recognised by the model (Document.is_architecture), '
        'never reported')

FORMAL_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z_0-9]*$')
TIME_RE = re.compile(r'^[0-9]+(\.[0-9]+)? [pnumkMG]?s$')
TYPE_RECORD = 'type'
RUN_RECORD = 'run'
REFERENCE_RECORD = 'architecture'
LEVEL_RECORD = 'level'
TIME_RECORD = 'time'
LABEL_RECORD = 'label'
NOT_ELEMENT_RECORDS = (LEVEL_RECORD, TIME_RECORD, LABEL_RECORD)
STATE_MACHINE_PARAMS = ('standardVersion', 'transitionOrder',
                        'eventPropagation', 'type')
BORDER_TOLERANCE = 0.01   # the coordinate tolerance of the suite


def _arch(ctx):
    return ctx.model is not None and ctx.model.is_architecture


def _architectures(ctx):
    return ctx.model.architectures if _arch(ctx) else []


def _nodes(ctx):
    for arch in _architectures(ctx):
        yield from iter_arch_nodes(arch)


def _containers(ctx):
    """(container, is a level) pairs: the roots and their levels."""
    for arch in _architectures(ctx):
        yield arch, False
        for child in arch.children:
            if isinstance(child, Level):
                yield child, True


def _elements(ctx):
    return [n for n in _nodes(ctx) if type(n) is Element]


# -- L3: the values -----------------------------------------------------------

@rule('arch-element-name', 'CGML-ARCH-4.1-1', 3, ERROR,
      'an element has dName, a formal name')
def _element_name(ctx):
    for element in _elements(ctx):
        if element.name is None or not FORMAL_NAME_RE.match(element.name):
            ctx.emit('arch-element-name',
                     'element %r: dName %r is not a formal name' %
                     (element.id, element.name), elem=element.elem)


@rule('arch-element-type', 'CGML-ARCH-4.1-2', 3, ERROR,
      'an element body starts with type/ <type>')
def _element_type(ctx):
    for element in _elements(ctx):
        first = element.records[0] if element.records else None
        if element.data is None:
            ctx.emit('arch-element-type',
                     'element %r has no body' % element.id, elem=element.elem)
        elif first is None or first.name != TYPE_RECORD:
            ctx.emit('arch-element-type',
                     'element %r: the first record is not type/' % element.id,
                     elem=element.elem)
        elif not first.value.strip() or any(c.isspace()
                                            for c in first.value.strip()):
            ctx.emit('arch-element-type',
                     'element %r: type %r is empty or has spaces' %
                     (element.id, first.value), elem=element.elem)


def _record_name_ok(name):
    parts = name.split('.')
    return len(parts) <= 2 and all(FORMAL_NAME_RE.match(p) for p in parts)


@rule('arch-record-names', 'CGML-ARCH-4.1-3', 3, ERROR,
      'the record names of an element are formal, unique, not reserved')
def _record_names(ctx):
    for element in _elements(ctx):
        for line, message in element.record_errors:
            ctx.emit('arch-record-names', 'element %r: %s (line %d)' %
                     (element.id, message, line + 1), elem=element.elem)
        seen = set()
        for rec in element.records:
            if not _record_name_ok(rec.name):
                ctx.emit('arch-record-names', 'element %r: record name %r' %
                         (element.id, rec.name), elem=element.elem)
            elif rec.name in NOT_ELEMENT_RECORDS:
                ctx.emit('arch-record-names',
                         'element %r: %s/ is not an element record' %
                         (element.id, rec.name), elem=element.elem)
            elif rec.name in seen:
                ctx.emit('arch-record-names',
                         'element %r: record %r is repeated' %
                         (element.id, rec.name), elem=element.elem)
            seen.add(rec.name)


@rule('arch-vertex-kind', 'CGML-ARCH-5-1', 3, ERROR,
      'dVertex is port or junction')
def _vertex_kind(ctx):
    for node in _nodes(ctx):
        if isinstance(node, Vertex) and \
                not isinstance(node, (Port, Junction)):
            ctx.emit('arch-vertex-kind',
                     'dVertex value %r is not admissible in an architecture' %
                     node.kind, elem=node.elem)


@rule('arch-junction-geometry', 'CGML-ARCH-5.2-1', 3, ERROR,
      'the geometry of a junction is a point')
def _junction_geometry(ctx):
    for node in _nodes(ctx):
        if isinstance(node, Junction) and node.geometry is not None \
                and not isinstance(node.geometry, Point):
            ctx.emit('arch-junction-geometry',
                     'junction %r has a rect geometry' % node.id,
                     elem=node.elem)


@rule('arch-connection-data', 'CGML-ARCH-6-2', 3, ERROR,
      'the dData of a connection is the single record label/')
def _connection_data(ctx):
    for arch in _architectures(ctx):
        for conn in arch.connections:
            if conn.data is None:
                continue
            names = [r.name for r in conn.records]
            if conn.record_errors or names != [LABEL_RECORD]:
                ctx.emit('arch-connection-data',
                         'connection %r: dData is not a single label/' %
                         conn.id, elem=conn.elem)


@rule('arch-run', 'CGML-ARCH-8-1', 3, ERROR,
      'an element has at most one non-empty run/')
def _run_record(ctx):
    for element in _elements(ctx):
        runs = [r.value for r in element.records if r.name == RUN_RECORD]
        if len(runs) > 1 or any(not value.strip() for value in runs):
            ctx.emit('arch-run',
                     'element %r: run/ is repeated or empty' % element.id,
                     elem=element.elem)


@rule('arch-reference', 'CGML-ARCH-10-1', 3, ERROR,
      'the architecture/ of an element is a non-empty path')
def _reference_record(ctx):
    for element in _elements(ctx):
        for rec in element.records:
            if rec.name == REFERENCE_RECORD and not rec.value.strip():
                ctx.emit('arch-reference',
                         'element %r: architecture/ is empty' % element.id,
                         elem=element.elem)


@rule('arch-level-time', 'CGML-ARCH-9-2', 3, ERROR,
      'the time/ of a level is a number and a time unit')
def _level_time(ctx):
    for node in _nodes(ctx):
        if not isinstance(node, Level):
            continue
        for rec in node.records:
            if rec.name == TIME_RECORD and \
                    not TIME_RE.match(rec.value.strip()):
                ctx.emit('arch-level-time',
                         'level %r: time/ %r is not a time' %
                         (node.id, rec.value), elem=node.elem)


@rule('arch-meta-params', 'CGML-ARCH-3.3-2', 3, WARNING,
      'the state machine metadata parameters are absent')
def _meta_params(ctx):
    if not _arch(ctx) or ctx.model.meta_comment is None:
        return
    for par in ctx.model.meta_params:
        if par.name in STATE_MACHINE_PARAMS:
            ctx.emit('arch-meta-params',
                     '%s/ is a state machine parameter' % par.name,
                     elem=ctx.model.meta_comment.elem)


@rule('arch-formal-comments', 'CGML-ARCH-11-2', 3, WARNING,
      'CGML_META is the only formal comment')
def _formal_comments(ctx):
    for node in _nodes(ctx):
        if isinstance(node, Comment) and \
                (node.kind or '').strip() == 'formal' and \
                node.name != META_NAME:
            ctx.emit('arch-formal-comments',
                     'formal comment %r (%s) in an architecture' %
                     (node.id, node.name), elem=node.elem)


# -- L4: the structure --------------------------------------------------------

@rule('arch-single-root', 'CGML-ARCH-3.2-1', 4, ERROR,
      'one root graph without a name')
def _single_root(ctx):
    archs = _architectures(ctx)
    if not _arch(ctx):
        return
    if len(archs) != 1:
        ctx.emit('arch-single-root',
                 '%d top-level graphs, expected one' % len(archs),
                 elem=archs[1].elem if archs[1:] else ctx.model.root)
    for arch in archs:
        if arch.name is not None:
            ctx.emit('arch-single-root', 'the root graph has a dName',
                     elem=arch.elem)


@rule('arch-meta', 'CGML-ARCH-3.3-1', 4, ERROR,
      'the root holds one unlinked CGML_META with name/, and platform/ when '
      'an element has run/')
def _meta(ctx):
    archs = _architectures(ctx)
    if not archs:
        return
    doc = ctx.model
    metas = [n for n in _nodes(ctx) if isinstance(n, Comment) and
             (n.kind or '').strip() == 'formal' and n.name == META_NAME]
    if doc.meta_comment is None:
        ctx.emit('arch-meta', 'no CGML_META in the root', elem=archs[0].elem)
        return
    for extra in metas[1:]:
        ctx.emit('arch-meta', 'a second CGML_META %r' % extra.id,
                 elem=extra.elem)
    required = ['name']
    if any(r.name == RUN_RECORD for e in _elements(ctx) for r in e.records):
        required.append('platform')
    for name in required:
        if doc.param(name) is None:
            ctx.emit('arch-meta', 'CGML_META has no %s/' % name,
                     elem=doc.meta_comment.elem)
    ids = {m.id for m in metas}
    for arch in archs:
        for link in arch.links:
            if link.source in ids or link.target in ids:
                ctx.emit('arch-meta', 'comment link %r on CGML_META' %
                         link.id, elem=link.elem)


@rule('arch-element-unique', 'CGML-ARCH-4.1-1', 4, ERROR,
      'the element names are unique in the document')
def _element_unique(ctx):
    seen = {}
    for element in _elements(ctx):
        if element.name is None:
            continue
        if element.name in seen:
            ctx.emit('arch-element-unique',
                     'elements %r and %r share the name %r' %
                     (seen[element.name], element.id, element.name),
                     elem=element.elem)
        seen.setdefault(element.name, element.id)


@rule('arch-ports', 'CGML-ARCH-5.1-1', 4, ERROR,
      'ports live in the nested graph of an element, which holds ports only')
def _ports(ctx):
    for container, _ in _containers(ctx):
        for child in container.children:
            if isinstance(child, Port):
                ctx.emit('arch-ports', 'port %r outside an element' %
                         child.id, elem=child.elem)
            elif type(child) is Element:
                for port in child.ports:
                    if not isinstance(port, Port):
                        ctx.emit('arch-ports',
                                 'node %r in the nested graph of element %r '
                                 'is not a port' % (port.id, child.id),
                                 elem=port.elem)
                    elif port.name is None:
                        ctx.emit('arch-ports', 'port %r has no dName' %
                                 port.id, elem=port.elem)


@rule('arch-port-names', 'CGML-ARCH-5.1-2', 4, ERROR,
      'the port names of an element are unique')
def _port_names(ctx):
    for element in _elements(ctx):
        seen = set()
        for port in element.ports:
            if not isinstance(port, Port) or port.name is None:
                continue
            if port.name in seen:
                ctx.emit('arch-port-names',
                         'element %r: port name %r is repeated' %
                         (element.id, port.name), elem=port.elem)
            seen.add(port.name)


@rule('arch-connection-ends', 'CGML-ARCH-6-1', 4, ERROR,
      'the ends of a connection are ports or junctions')
def _connection_ends(ctx):
    ends = {n.id: n for n in _nodes(ctx)}
    for arch in _architectures(ctx):
        for conn in arch.connections:
            for end in (conn.source, conn.target):
                if not isinstance(ends.get(end), (Port, Junction)):
                    ctx.emit('arch-connection-ends',
                             'connection %r: %r is not a port or a junction' %
                             (conn.id, end), elem=conn.elem)


@rule('arch-levels', 'CGML-ARCH-9-1', 4, ERROR,
      'a level is a named node of the root holding no level')
def _levels(ctx):
    for container, in_level in _containers(ctx):
        for child in container.children:
            if not isinstance(child, Level):
                continue
            if in_level:
                ctx.emit('arch-levels', 'level %r inside level %r' %
                         (child.id, container.id), elem=child.elem)
            if child.name is None:
                ctx.emit('arch-levels', 'level %r has no dName' % child.id,
                         elem=child.elem)


@rule('arch-mark', 'CGML-ARCH-9-4', 4, ERROR,
      'the level/ of CGML_META excludes the level nodes, its time/ is a time')
def _mark(ctx):
    if not _arch(ctx) or ctx.model.meta_comment is None:
        return
    elem = ctx.model.meta_comment.elem
    kind, time = ctx.model.param(LEVEL_RECORD), ctx.model.param(TIME_RECORD)
    if kind is not None and not kind.strip():
        ctx.emit('arch-mark', 'CGML_META: level/ is empty', elem=elem)
    if time is not None and not TIME_RE.match(time.strip()):
        ctx.emit('arch-mark', 'CGML_META: time/ %r is not a time' % time,
                 elem=elem)
    if kind is not None and any(isinstance(n, Level) for n in _nodes(ctx)):
        ctx.emit('arch-mark', 'level/ in CGML_META beside a level node',
                 elem=elem)


@rule('arch-comment-subjects', 'CGML-ARCH-11-1', 4, ERROR,
      'a comment link joins a comment and an element, a port, a junction, '
      'a connection or a level')
def _comment_subjects(ctx):
    nodes = {n.id: n for n in _nodes(ctx)}
    for arch in _architectures(ctx):
        edges = {c.id: c for c in arch.connections}
        for link in arch.links:
            if not isinstance(nodes.get(link.source), Comment):
                ctx.emit('arch-comment-subjects',
                         'comment link %r: source %r is not a comment' %
                         (link.id, link.source), elem=link.elem)
            subject = nodes.get(link.target, edges.get(link.target))
            if not isinstance(subject, (Element, Port, Junction, Connection)):
                ctx.emit('arch-comment-subjects',
                         'comment link %r: %r is not a subject' %
                         (link.id, link.target), elem=link.elem)


@rule('arch-edge-order', 'CGML-ARCH-3.2-3', 4, WARNING,
      'the edges follow the nodes of the root')
def _edge_order(ctx):
    for arch in _architectures(ctx):
        seen_edge = False
        for child in arch.elem:
            if child.tag == 'edge':
                seen_edge = True
            elif child.tag == 'node' and seen_edge:
                ctx.emit('arch-edge-order',
                         'node %r follows an edge of the root' %
                         child.get('id'), elem=child)


def _on_border(point, rect):
    def near(a, b):
        return abs(a - b) <= BORDER_TOLERANCE

    def within(a, size):
        return -BORDER_TOLERANCE <= a <= size + BORDER_TOLERANCE
    return ((near(point.x, 0) or near(point.x, rect.width)) and
            within(point.y, rect.height)) or \
        ((near(point.y, 0) or near(point.y, rect.height)) and
         within(point.x, rect.width))


@rule('arch-port-border', 'CGML-ARCH-5.1-3', 4, WARNING,
      'a port point lies on the border of its element')
def _port_border(ctx):
    for element in _elements(ctx):
        for port in element.ports:
            if not isinstance(port, Port) or port.geometry is None:
                continue
            if not isinstance(port.geometry, Point):
                ctx.emit('arch-port-border', 'port %r: the geometry is not a '
                         'point' % port.id, elem=port.elem)
            elif isinstance(element.geometry, Rect) and \
                    not _on_border(port.geometry, element.geometry):
                ctx.emit('arch-port-border',
                         'port %r lies off the border of %r' %
                         (port.id, element.id), elem=port.elem)
