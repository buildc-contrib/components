import tempfile
import unittest
from pathlib import Path

from closure import add_collectors, base_needs, close, components_root, features, pair_collectors, read


class ComponentsRoot(unittest.TestCase):
    def test_a_bare_components_node_names_the_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "buildc.kdl").write_text("schema-version 1\nlibrary { components }\n")
            self.assertEqual(components_root(root), root)

    def test_an_explicit_components_node_names_its_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "buildc.kdl").write_text(
                'schema-version 1\nlibrary { components "src" }\n'
            )
            self.assertEqual(components_root(root), root / "src")

    def test_a_repo_without_a_library_node_keeps_the_components_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "buildc.kdl").write_text("schema-version 1\n")
            self.assertEqual(components_root(root), root / "components")

    def test_a_folder_of_components_is_its_own_root(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(components_root(Path(temp)), Path(temp))


class BaseNeeds(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.components = Path(self.temp.name) / "components"

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, image, version=None, requires=""):
        directory = self.components / path
        directory.mkdir(parents=True, exist_ok=True)
        option = ""
        if version is not None:
            option = f'option "version" type="string" {{\n    default "{version}"\n}}\n'
        (directory / "component.kdl").write_text(
            f'schema-version 1\n\n{requires}base "{image}"\n{option}'
        )

    def test_requirements_come_from_the_base_built_from_the_reference(self):
        self.write("base-image/plain", "example.invalid/plain:{version}", "1")
        self.write(
            "base-image/seeded",
            "example.invalid/seeded:{version}",
            "1",
            'requires "bootc-base"\nrequires "network"\n',
        )

        self.assertEqual(
            base_needs(self.components, "example.invalid/seeded:1"),
            ([], ["bootc-base", "network"], []),
        )

    def test_a_second_tree_can_hold_the_base(self):
        with tempfile.TemporaryDirectory() as temp:
            other = Path(temp) / "components"
            directory = other / "base-image" / "plain"
            directory.mkdir(parents=True)
            (directory / "component.kdl").write_text(
                'schema-version 1\n\nbase "example.invalid/plain:{version}"\n'
                'option "version" type="string" {\n    default "1"\n}\n'
            )

            self.assertEqual(
                base_needs([self.components, other], "example.invalid/plain:1"),
                ([], [], []),
            )

    def test_a_block_lists_requirements_beside_its_line_form(self):
        self.write(
            "base-image/seeded",
            "example.invalid/seeded:1",
            requires='requires "bootc-base"\nrequires {\n    "network"\n}\n'
            'os-release { edition "server" }\n',
        )

        self.assertEqual(
            base_needs(self.components, "example.invalid/seeded:1"),
            ([], ["bootc-base", "network"], ["os-release"]),
        )

    def test_the_version_default_is_written_into_the_reference(self):
        self.write("base-image/seeded", "example.invalid/seeded:{version}", "2")

        with self.assertRaisesRegex(SystemExit, "no base component"):
            base_needs(self.components, "example.invalid/seeded:1")

    def test_a_component_that_is_not_a_base_is_passed_over(self):
        directory = self.components / "tools"
        directory.mkdir(parents=True)
        (directory / "component.kdl").write_text('description "built on example.invalid/tools:1"\n')

        with self.assertRaisesRegex(SystemExit, "no base component"):
            base_needs(self.components, "example.invalid/tools:1")

    def test_a_digest_matches_its_tag(self):
        self.write("base-image/seeded", "example.invalid/seeded:1")

        self.assertEqual(
            base_needs(self.components, "example.invalid/seeded:1@sha256:abc"), ([], [], [])
        )

    def test_two_bases_on_one_reference_stop_the_leg(self):
        self.write("base-image/one", "example.invalid/duplicate:1")
        self.write("base-image/two", "example.invalid/duplicate:1")

        with self.assertRaisesRegex(SystemExit, "more than one base component"):
            base_needs(self.components, "example.invalid/duplicate:1")


class Close(unittest.TestCase):
    COMPONENTS = {
        "build-environment/dnf": (set(), {"build-environment"}, set(), set()),
        "os-release": (set(), {"os-release"}, set(), set()),
        "bootc-base/apt": (set(), {"bootc-base"}, {"container-runtime"}, set()),
        "container-environment/runtime/podman": (set(), {"container-runtime"}, set(), set()),
        "editor": (set(), {"editor"}, {"build-environment"}, set()),
        "suite": (set(), {"suite"}, set(), {"os-release"}),
    }

    def test_a_component_the_base_lists_is_never_printed(self):
        needs = ([], [], ["build-environment/dnf"])
        printed = close(self.COMPONENTS, {"distro/fedora", "lineage/fedora"}, needs, ["editor", "build-environment/dnf"])

        self.assertEqual(printed, ["editor"])

    def test_a_capability_the_base_provides_needs_no_component(self):
        components = dict(self.COMPONENTS)
        components["desktop/gnome"] = (set(), {"graphical-session"}, set(), set())
        components["browser"] = (set(), {"browser"}, {"graphical-session"}, set())
        needs = ({"graphical-session"}, [], [])

        self.assertEqual(close(components, {"distro/fedora", "lineage/fedora"}, needs, ["browser"]), ["browser"])

    def test_what_a_component_the_base_lists_requires_is_printed(self):
        needs = ([], [], ["bootc-base/apt"])
        printed = close(self.COMPONENTS, {"distro/debian", "lineage/debian"}, needs, [])

        self.assertEqual(printed, ["container-environment/runtime/podman"])

    def test_a_component_a_printed_component_lists_is_never_printed(self):
        printed = close(self.COMPONENTS, {"distro/fedora", "lineage/fedora"}, ([], [], []), ["suite"])

        self.assertEqual(printed, ["suite"])


class TreeCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.components = Path(self.temp.name) / "components"

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, text):
        directory = self.components / path
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "component.kdl").write_text(text)
        return directory / "component.kdl"


class Read(TreeCase):
    def test_a_component_path_takes_the_option_default(self):
        manifest = self.write(
            "media-codecs",
            'schema-version 1\n\noption "repo" type="string" {\n    default "fedora-free"\n}\n'
            '"/media-codecs/{repo}"\n',
        )

        self.assertEqual(read(manifest, "media-codecs", {"distro/fedora", "lineage/fedora"})[3], {"media-codecs/fedora-free"})

    def test_a_component_path_before_the_option_still_resolves(self):
        manifest = self.write(
            "media-codecs",
            'schema-version 1\n\n"/media-codecs/{repo}"\n\n'
            'option "repo" type="string" {\n    default "fedora-free"\n}\n',
        )

        self.assertEqual(read(manifest, "media-codecs", {"distro/fedora", "lineage/fedora"})[3], {"media-codecs/fedora-free"})

    def test_a_component_path_without_a_default_stays_unresolved(self):
        manifest = self.write(
            "media-codecs",
            'schema-version 1\n\noption "repo" type="string" {\n    description "x"\n}\n'
            '"/media-codecs/{repo}"\n',
        )

        self.assertEqual(read(manifest, "media-codecs", {"distro/fedora", "lineage/fedora"})[3], {"media-codecs/{repo}"})


class ReadTree(TreeCase):
    def test_a_dotted_node_lists_the_paths_that_nested_nodes_list(self):
        for text in ('flatpak.install library="buildc"\n', 'flatpak library="buildc" {\n    install\n}\n'):
            manifest = self.write("image", f"schema-version 1\n{text}")

            self.assertEqual(read(manifest, "image", "fedora")[3], {"flatpak", "flatpak/install"})

    def test_a_quoted_simple_name_is_a_component_path(self):
        manifest = self.write("image", 'schema-version 1\n"os-release"\n')

        self.assertEqual(read(manifest, "image", "fedora")[3], {"os-release"})

    def test_a_component_named_remove_is_a_component_path(self):
        manifest = self.write("image", 'schema-version 1\nremove\n')

        self.assertEqual(read(manifest, "image", {"distro/fedora", "lineage/fedora"})[3], {"remove"})

    def test_a_nested_component_named_remove_is_a_component_path(self):
        manifest = self.write(
            "image", 'schema-version 1\n"/tools" {\n    remove\n}\n'
        )

        self.assertEqual(read(manifest, "image", {"distro/fedora", "lineage/fedora"})[3], {"tools", "tools/remove"})

    def test_a_list_value_block_is_not_a_component_path(self):
        manifest = self.write(
            "image",
            'schema-version 1\nflatpak {\n    flatpaks {\n'
            '        "a"\n        remove "b"\n    }\n}\n',
        )

        self.assertEqual(read(manifest, "image", {"distro/fedora", "lineage/fedora"})[3], {"flatpak"})


class PairCollectors(unittest.TestCase):
    def test_a_contributor_reaches_each_leg_that_collects_its_file(self):
        groups = [["one"], ["two"]]
        texts = {
            "one": 'collects "a.list"\n',
            "two": 'collects "b.list"\n',
            "both": 'contributes "a.list"\ncontributes "b.list"\n',
        }

        pair_collectors(groups, texts)

        self.assertEqual(groups, [["one", "both"], ["two", "both"]])


class AddCollectors(TreeCase):
    def test_a_shipped_file_brings_its_collector_into_the_group(self):
        self.write("flatpak", 'collects "flatpaks.list"\n')
        self.write("app", "schema-version 1\n").with_name("flatpaks.list").write_text("org.example.App\n")
        self.write("tool", "schema-version 1\n")
        names = ["flatpak", "app", "tool"]
        texts = {name: (self.components / name / "component.kdl").read_text() for name in names}
        dirs = {name: self.components / name for name in names}
        groups = [["app"], ["tool"]]

        add_collectors(groups, texts, dirs)

        self.assertEqual(groups, [["app", "flatpak"], ["tool"]])

    def test_a_declared_contribution_brings_its_collector_into_the_group(self):
        texts = {"just": 'collects "justfile.inc"\n', "menu": 'contributes "justfile.inc"\n'}
        dirs = {name: self.components / name for name in texts}
        groups = [["menu"]]

        add_collectors(groups, texts, dirs)

        self.assertEqual(groups, [["menu", "just"]])


class Features(TreeCase):
    def test_a_base_and_an_option_directory_are_not_features(self):
        self.write("base-image/fedora", 'schema-version 1\n\nbase "example.invalid/fedora:1"\n')
        self.write("media-codecs/fedora-free", 'schema-version 1\n\ntargets "distro/fedora"\n')
        self.write("media-codecs/rpm-fusion", 'schema-version 1\n\ntargets "distro/fedora"\n')
        self.write("media-codecs/negativo17", 'schema-version 1\n\ntargets "distro/fedora"\n')
        self.write(
            "media-codecs",
            'schema-version 1\n\noption "repo" type="string" {\n    default "fedora-free"\n}\n'
            '"/media-codecs/{repo}"\n',
        )
        self.write("build-environment/dnf", 'schema-version 1\n')

        self.assertEqual(features(self.components), ["build-environment/dnf", "media-codecs"])


if __name__ == "__main__":
    unittest.main()
