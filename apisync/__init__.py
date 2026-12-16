from .engines.engines import BasicEngine, create_engine
from .outputs.outputs import create_output
from .parsers.parsers import create_parser


def create_pull(
    api_type: str,
    output_type: str,
    parser_type: str,
    response_type: str,
    engine_kwargs: dict | None = None,
    output_kwargs: dict | None = None,
    parser_kwargs: dict | None = None,
) -> BasicEngine:
    engine_kwargs = engine_kwargs or {}
    output_kwargs = output_kwargs or {}
    parser_kwargs = parser_kwargs or {}
    return create_engine(
        engine_type=api_type,
        output=create_output(
            output_type=output_type,
            parser=create_parser(parser_type=parser_type, **parser_kwargs),
            raw_type=response_type,
            **output_kwargs,
        ),
        **engine_kwargs,
    )
