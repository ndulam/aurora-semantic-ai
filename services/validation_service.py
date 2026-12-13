
from pathlib import Path

from rdflib import Graph, Namespace, RDF
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

SH = Namespace("http://www.w3.org/ns/shacl#")


class ValidationService:

    def __init__(self, shapes_file=None):

        if shapes_file is None:
            shapes_file = (
                    BASE_DIR
                    / "validation"
                    / "aurora-shapes.ttl"
            )

        self.shapes_graph = Graph()

        self.shapes_graph.parse(
            shapes_file,
            format="turtle"
        )

        self.report_graph = None
        self.report_text = None
        self.conforms = None

    def validate_graph(self, data_graph):

        (
            self.conforms,
            self.report_graph,
            self.report_text
        ) = validate(
            data_graph=data_graph,
            shacl_graph=self.shapes_graph,
            inference="none",
            abort_on_first=False,
            allow_infos=False,
            allow_warnings=False
        )

        return self.get_results()

    def _format_path(self, path):

        if path is None:
            return None

        inverse = self.report_graph.value(
            path,
            SH.inversePath
        )

        if inverse is not None:
            return f"inverse({inverse})"

        return str(path)

    def get_results(self):

        if self.report_graph is None:
            raise RuntimeError(
                "Validation has not been executed."
            )

        violations = []

        for result in self.report_graph.subjects(
                RDF.type,
                SH.ValidationResult
        ):

            def get_value(predicate):
                value = self.report_graph.value(
                    result,
                    predicate
                )
                return (
                    str(value)
                    if value is not None
                    else None
                )

            path = self.report_graph.value(
                result,
                SH.resultPath
            )

            violations.append({
                "focus_node": get_value(SH.focusNode),
                "property_path": self._format_path(path),
                "value": get_value(SH.value),
                "severity": get_value(SH.resultSeverity),
                "constraint": get_value(
                    SH.sourceConstraintComponent
                ),
                "message": get_value(SH.resultMessage)
            })

        violations.sort(
            key=lambda item: (
                item["focus_node"] or "",
                item["property_path"] or "",
                item["constraint"] or ""
            )
        )

        return {
            "conforms": self.conforms,
            "violation_count": len(violations),
            "violations": violations
        }

    def save_report(self, destination):

        if self.report_graph is None:
            raise RuntimeError(
                "Validation has not been executed."
            )

        self.report_graph.serialize(
            destination=destination,
            format="turtle"
        )
