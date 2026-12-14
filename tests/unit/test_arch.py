# -----------------------------------------------------------------------------
# The Cyberiada State Machine Python 3 Library
#
# The architecture documents of the core (EXT-ARCH)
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
"""The architecture documents of the core (EXT-ARCH)."""
import xml.etree.ElementTree as ET

import pytest
from cyberiadaml_py import core
from cyberiadaml_py.core.meta import Param

from .docbuilder import minimal

NS = '{http://graphml.graphdrawing.org/xmlns}'

ARCH = """\
<?xml version="1.0" encoding="utf-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <data key="gFormat">Cyberiada-GraphML-Architecture-1.0</data>
  <key id="dName" for="node" attr.name="name" attr.type="string"/>
  <key id="dData" for="node" attr.name="data" attr.type="string"/>
  <key id="dData" for="edge" attr.name="data" attr.type="string"/>
  <key id="dNote" for="node" attr.name="note" attr.type="string"/>
  <key id="dVertex" for="node" attr.name="vertex" attr.type="string"/>
  <key id="dPivot" for="edge" attr.name="pivot" attr.type="string"/>
  <graph id="G" edgedefault="directed">
    <node id="lScenario">
      <data key="dName">Scenario</data>
      <data key="dData">level/ scenario

time/ 10 ms</data>
      <graph id="lScenario:">
        <node id="ok">
          <data key="dName">ok</data>
          <data key="dData">type/ button

name/ Start</data>
          <graph id="ok:">
            <node id="ok:1">
              <data key="dVertex">port</data>
              <data key="dName">1</data>
            </node>
          </graph>
        </node>
      </graph>
    </node>
    <node id="j1">
      <data key="dVertex">junction</data>
    </node>
    <node id="note">
      <data key="dNote">informal</data>
      <data key="dData">the start button</data>
    </node>
    <node id="nMeta">
      <data key="dNote">formal</data>
      <data key="dName">CGML_META</data>
      <data key="dData">name/ Box

platform/ ArduinoUno</data>
    </node>
    <edge id="w1" source="ok:1" target="j1">
      <data key="dData">label/ wire</data>
    </edge>
    <edge id="note-ok" source="note" target="ok">
      <data key="dPivot"/>
    </edge>
  </graph>
</graphml>
"""


def test_architecture_refused_without_the_option():
    """Check a program reading state machines never takes an architecture."""
    for strict in (True, False):
        with pytest.raises(core.CGMLError) as error:
            core.read(ARCH, strict=strict)
        assert error.value.findings[-1].rule == 'arch-option'
        assert error.value.findings[-1].req == 'CGML-ARCH-3.1-2'
        assert 'architecture option' in str(error.value)


def test_architecture_model():
    """Check the model of an architecture read with the option."""
    document = core.read(ARCH, strict=True, architecture=True)
    assert document.is_architecture and not document.machines
    assert document.label == core.FORMAT_ARCHITECTURE
    assert not document.is_fa
    assert document.param('platform') == 'ArduinoUno'
    arch = document.architecture
    assert arch.id == 'G'
    level = arch.children[0]
    assert isinstance(level, core.Level)
    assert level.record('time') == '10 ms'
    element = level.children[0]
    assert isinstance(element, core.Element)
    assert element.record('type') == 'button'
    assert [(r.name, r.value) for r in element.records] == \
        [('type', 'button'), ('name', 'Start')]
    assert element.parent is level and element.line is not None
    port = element.ports[0]
    assert isinstance(port, core.Port) and port.name == '1'
    assert isinstance(arch.children[1], core.Junction)
    connection = arch.connections[0]
    assert isinstance(connection, core.Connection)
    assert [(r.name, r.value) for r in connection.records] == \
        [('label', 'wire')]
    assert arch.links[0].target == 'ok'


def test_option_changes_no_state_machine():
    """Check the option reads a state machine document as it is."""
    text = minimal()
    plain = core.read(text, strict=True)
    optioned = core.read(text, strict=True, architecture=True)
    assert not optioned.is_architecture and optioned.machines
    assert core.dump(optioned) == core.dump(plain)


def test_write_architecture_dialect():
    """Check an architecture is written in its dialect and read back."""
    document = core.read(ARCH, strict=True, architecture=True)
    text = core.write(document)
    root = ET.fromstring(text)
    assert root.find(NS + 'data').text == core.FORMAT_ARCHITECTURE
    graph = root.find(NS + 'graph')
    keys = {d.get('key') for d in graph.iter(NS + 'data')}
    assert 'dStateMachine' not in keys
    assert 'standardVersion' not in text
    nodes = graph.findall(NS + 'node')
    assert nodes[0].get('id') == 'nMeta'
    assert [c.tag for c in graph][-2:] == [NS + 'edge', NS + 'edge']
    again = core.read(text, strict=True, architecture=True)
    assert core.dump(again) == core.dump(document)


def test_write_built_architecture():
    """Check a model built in memory: the records and the nested graph."""
    element = core.Element('uno', None, name='uno',
                           records=[Param('type', 'arduino-uno-r3', 0),
                                    Param('run', 'main.graphml', 1)],
                           geometry=core.Rect(0, 0, 100, 60),
                           ports=[core.Port('uno:D2', None, name='D2',
                                            kind='port',
                                            geometry=core.Point(50, 0))])
    junction = core.Junction('j1', None, kind='junction',
                             geometry=core.Point(50, -40))
    connection = core.Connection('w1', None, source='uno:D2', target='j1',
                                 records=[Param('label', 'wire', 0)])
    arch = core.Architecture('G', None, children=[element, junction],
                             connections=[connection])
    document = core.Document(None, format=core.FORMAT_ARCHITECTURE,
                             is_architecture=True, architectures=[arch],
                             meta_params=[Param('name', 'Built', 0),
                                          Param('platform', 'ArduinoUno', 1)])
    text = core.write(document)
    assert '<graph id="uno:">' in text
    assert 'type/ arduino-uno-r3\n\nrun/ main.graphml' in text
    again = core.read(text, strict=True, architecture=True)
    assert again.param('name') == 'Built'
    assert again.architecture.children[0].id == 'nMeta'
    built = again.architecture.children[1]
    assert built.record('run') == 'main.graphml'
    assert built.ports[0].geometry == core.Point(50, 0)
    assert again.architecture.connections[0].records[0].value == 'wire'


def test_draft_architecture():
    """Check a draft: refused strictly, read permissively with findings."""
    draft = ARCH.replace('type/ button', 'kind/ button')
    with pytest.raises(core.CGMLError) as error:
        core.read(draft, strict=True, architecture=True)
    assert 'CGML-ARCH-4.1-2' in {f.req for f in error.value.findings}
    document = core.read(draft, architecture=True)
    assert 'CGML-ARCH-4.1-2' in {f.req for f in document.findings}
    with pytest.raises(core.CGMLError):
        core.write(document)
