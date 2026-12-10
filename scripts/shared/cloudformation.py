"""Parse CloudFormation YAML safely, without evaluating intrinsic functions."""

from pathlib import Path

import yaml


class CloudFormationLoader(yaml.SafeLoader):
    """Preserve CloudFormation intrinsic tags as structured values."""


def construct_intrinsic(loader, tag_suffix, node):
    """Represent !Sub and other intrinsic tags as dictionaries."""
    if isinstance(node, yaml.ScalarNode):
        value = loader.construct_scalar(node)
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node)
    else:
        value = loader.construct_mapping(node)
    return {tag_suffix: value}


CloudFormationLoader.add_multi_constructor("!", construct_intrinsic)


def read_cloudformation_template(path: Path):
    """Return parsed template plus unmodified bytes for SHA-256 previews."""
    raw = Path(path).read_bytes()
    template = yaml.load(raw.decode("utf-8"), Loader=CloudFormationLoader)
    if not isinstance(template, dict):
        raise ValueError("CloudFormation template must be an object")
    return template, raw
