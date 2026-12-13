
from copy import deepcopy
from pathlib import Path
from time import perf_counter

from rdflib import Graph, Namespace, RDF, Literal
from rdflib.namespace import SH, XSD
from owlrl import DeductiveClosure, OWLRL_Semantics

from services.validation_service import ValidationService


BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")


class ValidationExplorerService:

    SCENARIOS = {
        "valid": "Valid knowledge baseline",
        "missing_id": "Missing portfolio identifier",
        "invalid_value": "Invalid market value",
        "negative_value": "Negative market value",
        "missing_owner": "Missing customer ownership",
        "missing_holdings": "Missing financial products",
        "unknown_product": "Unknown product reference",
        "duplicate_id": "Multiple portfolio identifiers",
        "invalid_portfolio": "Incomplete portfolio PF999",
    }

    def __init__(self, knowledge_service):

        self.service = knowledge_service

        self.input_shapes_file = (
                BASE_DIR / "validation" / "aurora-shapes.ttl"
        )

        self.inferred_shapes_file = (
                BASE_DIR / "validation" / "inferred-shapes.ttl"
        )

    @staticmethod
    def local_name(value):

        if value is None:
            return None

        return str(value).rsplit("#", 1)[-1].rsplit("/", 1)[-1]

    @staticmethod
    def copy_graph(source):

        target = Graph()

        for prefix, namespace in source.namespaces():
            target.bind(prefix, namespace)

        for triple in source:
            target.add(triple)

        return target

    def get_overview(self):

        result = deepcopy(
            self.service.get_validation_status()
        )

        return {
            "status": result["status"],
            "asserted_triples": len(self.service.asserted),
            "reasoned_triples": len(self.service.reasoned),
            "input_validation": result.get(
                "input_validation", {}
            ),
            "inferred_validation": result.get(
                "inferred_validation", {}
            ),
        }

    def get_scenarios(self):

        return dict(self.SCENARIOS)

    def _get_shapes_file(self, stage):

        if stage == "input":
            return self.input_shapes_file

        if stage == "inferred":
            return self.inferred_shapes_file

        raise ValueError(
            f"Unknown validation stage: {stage}"
        )

    def get_shapes_source(self, stage="input"):

        return self._get_shapes_file(stage).read_text(
            encoding="utf-8"
        )

    def _format_path(self, graph, path):

        if path is None:
            return None

        inverse = graph.value(path, SH.inversePath)

        if inverse is not None:
            return f"inverse({self.local_name(inverse)})"

        return self.local_name(path)

    def get_constraints(self, stage="input"):

        shapes_file = self._get_shapes_file(stage)

        graph = Graph()
        graph.parse(shapes_file, format="turtle")

        constraints = []

        for shape in graph.subjects(RDF.type, SH.NodeShape):

            targets = list(
                graph.objects(shape, SH.targetClass)
            )

            for target in targets:

                for property_shape in graph.objects(
                        shape, SH.property
                ):

                    path = graph.value(
                        property_shape, SH.path
                    )

                    rules = []

                    supported_rules = [
                        (SH.minCount, "Minimum count"),
                        (SH.maxCount, "Maximum count"),
                        (SH.datatype, "Datatype"),
                        (SH["class"], "Required class"),
                        (SH.minInclusive, "Minimum value"),
                        (SH.maxInclusive, "Maximum value"),
                    ]

                    for predicate, label in supported_rules:

                        for value in graph.objects(
                                property_shape, predicate
                        ):

                            if isinstance(value, Literal):
                                formatted = str(value)
                            else:
                                formatted = self.local_name(
                                    value
                                )

                            rules.append(
                                f"{label}: {formatted}"
                            )

                    alternatives = graph.value(
                        property_shape, SH["or"]
                    )

                    if alternatives is not None:

                        datatypes = []

                        for alternative in graph.items(
                                alternatives
                        ):

                            datatype = graph.value(
                                alternative, SH.datatype
                            )

                            if datatype is not None:
                                datatypes.append(
                                    self.local_name(datatype)
                                )

                        if datatypes:
                            rules.append(
                                "Allowed datatype: "
                                + " OR ".join(datatypes)
                            )

                    messages = [
                        str(message)
                        for message in graph.objects(
                            property_shape, SH.message
                        )
                    ]

                    constraints.append({
                        "shape": self.local_name(shape),
                        "business_concept": self.local_name(
                            target
                        ),
                        "property": self._format_path(
                            graph, path
                        ),
                        "constraints": "; ".join(rules),
                        "message": " | ".join(messages),
                        "stage": stage,
                    })

        return sorted(
            constraints,
            key=lambda row: (
                row["business_concept"],
                row["property"] or "",
            ),
        )

    def _validate(self, graph, stage="input"):

        validator = ValidationService(
            self._get_shapes_file(stage)
        )

        start = perf_counter()

        result = validator.validate_graph(graph)

        elapsed = perf_counter() - start

        report_turtle = validator.report_graph.serialize(
            format="turtle"
        )

        return {
            **result,
            "stage": stage,
            "validation_seconds": round(elapsed, 4),
            "report_turtle": report_turtle,
        }

    def _expand(self, graph):

        expanded = self.copy_graph(graph)

        start = perf_counter()

        DeductiveClosure(
            OWLRL_Semantics
        ).expand(expanded)

        elapsed = perf_counter() - start

        return expanded, round(elapsed, 4)

    def build_candidate(self, scenario):

        if scenario not in self.SCENARIOS:
            raise ValueError(
                f"Unknown scenario: {scenario}"
            )

        graph = self.copy_graph(
            self.service.asserted
        )

        changes = []

        if scenario == "missing_id":

            graph.remove(
                (AW.PF101, AW.portfolioId, None)
            )

            changes.append(
                "Removed portfolioId from PF101."
            )

        elif scenario == "invalid_value":

            graph.set(
                (
                    AW.PF101,
                    AW.marketValue,
                    Literal("Banana"),
                )
            )

            changes.append(
                'Changed PF101 marketValue to "Banana".'
            )

        elif scenario == "negative_value":

            graph.set(
                (
                    AW.PF101,
                    AW.marketValue,
                    Literal(-100, datatype=XSD.integer),
                )
            )

            changes.append(
                "Changed PF101 marketValue to -100."
            )

        elif scenario == "missing_owner":

            graph.remove(
                (None, AW.ownsPortfolio, AW.PF101)
            )

            changes.append(
                "Removed ownership relationships for PF101."
            )

        elif scenario == "missing_holdings":

            graph.remove(
                (AW.PF101, AW.holdsProduct, None)
            )

            changes.append(
                "Removed all product holdings from PF101."
            )

        elif scenario == "unknown_product":

            graph.add(
                (
                    AW.PF101,
                    AW.holdsProduct,
                    AW.UnknownProduct,
                )
            )

            changes.append(
                "Added an unregistered product reference."
            )

        elif scenario == "duplicate_id":

            graph.add(
                (
                    AW.PF101,
                    AW.portfolioId,
                    Literal("PF101-SECOND"),
                )
            )

            changes.append(
                "Added a second identifier to PF101."
            )

        elif scenario == "invalid_portfolio":

            graph.add(
                (AW.PF999, RDF.type, AW.Portfolio)
            )

            graph.add(
                (
                    AW.PF999,
                    AW.marketValue,
                    Literal("Banana"),
                )
            )

            changes.append(
                "Introduced incomplete portfolio PF999."
            )

        else:

            changes.append(
                "No changes to the baseline knowledge."
            )

        return graph, changes

    def run_experiment(self, scenario):

        candidate, changes = self.build_candidate(
            scenario
        )

        added = set(candidate) - set(
            self.service.asserted
        )

        removed = set(self.service.asserted) - set(
            candidate
        )

        candidate_count = len(candidate)

        input_result = self._validate(
            candidate, "input"
        )

        result = {
            "scenario": scenario,
            "scenario_name": self.SCENARIOS[scenario],
            "changes": changes,
            "added_triples": len(added),
            "removed_triples": len(removed),
            "candidate_triples": candidate_count,
            "input_validation": input_result,
            "inferred_validation": None,
            "reasoned_triples": None,
            "reasoning_seconds": None,
            "reasoning_executed": False,
        }

        if not input_result["conforms"]:

            result["status"] = "REJECTED"
            result["stage"] = "INPUT_VALIDATION"

            return result

        expanded, elapsed = self._expand(candidate)

        inferred_result = self._validate(
            expanded, "inferred"
        )

        result.update({
            "reasoning_executed": True,
            "reasoned_triples": len(expanded),
            "reasoning_seconds": elapsed,
            "inferred_validation": inferred_result,
        })

        if not inferred_result["conforms"]:

            result["status"] = "REJECTED"
            result["stage"] = "INFERRED_VALIDATION"

        else:

            result["status"] = "ACCEPTED"
            result["stage"] = "COMPLETE"

        return result

    def compare_exposure_validation(self):

        asserted = self.copy_graph(
            self.service.asserted
        )

        before = self._validate(
            asserted, "inferred"
        )

        expanded, elapsed = self._expand(asserted)

        after = self._validate(
            expanded, "inferred"
        )

        return {
            "before_reasoning": before,
            "after_reasoning": after,
            "asserted_triples": len(asserted),
            "reasoned_triples": len(expanded),
            "reasoning_seconds": elapsed,
        }

    def compare_unknown_product(self):

        candidate, _ = self.build_candidate(
            "unknown_product"
        )

        before_type = (
                          AW.UnknownProduct,
                          RDF.type,
                          AW.FinancialProduct,
                      ) in candidate

        before = self._validate(
            candidate, "input"
        )

        expanded, elapsed = self._expand(candidate)

        after_type = (
                         AW.UnknownProduct,
                         RDF.type,
                         AW.FinancialProduct,
                     ) in expanded

        after = self._validate(
            expanded, "input"
        )

        return {
            "type_before_reasoning": before_type,
            "type_after_reasoning": after_type,
            "before_reasoning": before,
            "after_reasoning": after,
            "reasoning_seconds": elapsed,
        }

    def get_baseline_reports(self):

        return {
            "input": self._validate(
                self.copy_graph(self.service.asserted),
                "input",
            ),
            "inferred": self._validate(
                self.copy_graph(self.service.reasoned),
                "inferred",
            ),
        }
