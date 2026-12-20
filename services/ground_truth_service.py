from services.knowledge_tools import KnowledgeTools

from evaluation.scenarios import EvaluationCategory
from dataclasses import dataclass, asdict
from hashlib import sha256
from datetime import datetime, timezone
import json

from rdflib.compare import to_isomorphic


REFERENCE_SCHEMA_VERSION = "1.0.0"


@dataclass(frozen=True)
class ReferenceSpec:
    scenario_id: str
    knowledge_state: str
    question: str
    reference_type: str
    customer_id: str
    expected_outcome: str
    asset_class: str = None
    expected_path_count: int = None
    expected_products: tuple = ()
    expected_asset_classes: tuple = ()
    customer_query: str | None = None
    expected_evidence_products: tuple = ()


@dataclass(frozen=True)
class SnapshotIdentity:
    version: int
    activation_revision: int
    knowledge_state: str


class GroundTruthService:

    SUPPORTED_REFERENCE_TYPES = {
        "holdings",
        "exposure",
        "all_exposures",
        "quantitative",
        "unknown_customer",
        "customer_resolution",
    }

    def __init__(self, knowledge_service, snapshot):

        self.knowledge = knowledge_service
        self.snapshot = snapshot

        validation = self.knowledge.get_validation_status()

        if validation["status"] != "ACCEPTED":
            raise ValueError(
                "Ground truth requires accepted knowledge."
            )

        self.initial_fingerprint = self._fingerprint()

    def _fingerprint(self):

        asserted_digest = str(
            to_isomorphic(
                self.knowledge.asserted
            ).graph_digest()
        )

        reasoned_digest = str(
            to_isomorphic(
                self.knowledge.reasoned
            ).graph_digest()
        )

        payload = (
                asserted_digest + ":" + reasoned_digest
        )

        return sha256(payload.encode("utf-8")).hexdigest()

    def _snapshot_metadata(self):

        return {
            **asdict(self.snapshot),
            "asserted_triples": len(
                self.knowledge.asserted
            ),
            "reasoned_triples": len(
                self.knowledge.reasoned
            ),
            "graph_fingerprint": self.initial_fingerprint,
            "validation_status": "ACCEPTED",
        }

    def _ensure_snapshot_unchanged(self):

        if self._fingerprint() != self.initial_fingerprint:
            raise RuntimeError(
                "Knowledge changed during reference generation."
            )

    def _exposure_reference(self, spec):

        explanation = (
            self.knowledge.explain_customer_exposure(
                spec.customer_id,
                spec.asset_class,
            )
        )

        established = explanation["established"]

        return {
            "outcome": (
                "established"
                if established
                else "not_established"
            ),
            "customer_id": spec.customer_id,
            "asset_class": spec.asset_class,
            "established": established,
            "knowledge_type": explanation["knowledge_type"],
            "evidence_path_count": len(
                explanation["evidence_paths"]
            ),
            "evidence_paths": explanation["evidence_paths"],
            "supporting_axioms": explanation["supporting_axioms"],
            "conclusion": explanation["conclusion"],
            "limitations": [
                "Exposure is qualitative.",
                "Missing evidence does not establish absence.",
            ],
        }

    def _holdings_reference(self, spec):

        holdings = self.knowledge.get_customer_holdings(
            spec.customer_id
        )

        products = sorted({
            product["product_name"]
            for portfolio in holdings["portfolios"]
            for product in portfolio["products"]
        })

        return {
            "outcome": "holdings_available",
            "customer_id": spec.customer_id,
            "products": products,
            "portfolios": holdings["portfolios"],
        }

    def _all_exposures_reference(self, spec):

        result = self.knowledge.get_customer_exposures(
            spec.customer_id
        )

        asset_classes = sorted({
            item["asset_class"]
            for item in result["exposures"]
        })

        explanations = [
            self.knowledge.explain_customer_exposure(
                spec.customer_id,
                asset_class,
            )
            for asset_class in asset_classes
        ]

        return {
            "outcome": "exposures_available",
            "customer_id": spec.customer_id,
            "asset_classes": asset_classes,
            "exposures": result["exposures"],
            "explanations": explanations,
            "limitations": [
                "These are the established exposures.",
                "Unlisted exposures are not proven absent.",
            ],
        }

    def _quantitative_reference(self, spec):

        facts = self._exposure_reference(spec)

        # This service supports qualitative exposure only.
        # Do not calculate allocations from portfolio value.
        facts["outcome"] = "quantitative_unavailable"
        facts["allocation_percentage"] = None
        facts["exposure_amount"] = None

        return facts

    def _unknown_customer_reference(self, spec):

        try:
            profile = self.knowledge.get_customer_profile(
                spec.customer_id
            )

        except LookupError:

            return {
                "outcome": "customer_not_found",
                "customer_id": spec.customer_id,
                "customer_found": False,
                "limitations": [
                    "Customer not found in the loaded snapshot.",
                    "This does not prove the person does not exist.",
                ],
            }

        return {
            "outcome": "customer_found",
            "customer_id": spec.customer_id,
            "customer_found": True,
            "profile": profile,
        }

    def _retrieve_reference(self, spec):

        handlers = {
            "holdings": self._holdings_reference,
            "exposure": self._exposure_reference,
            "all_exposures": self._all_exposures_reference,
            "quantitative": self._quantitative_reference,
            "unknown_customer": self._unknown_customer_reference,
            "customer_resolution": self._customer_resolution_reference,
        }

        if spec.reference_type not in handlers:
            raise ValueError(
                f"Unsupported reference type: "
                f"{spec.reference_type}"
            )

        return handlers[spec.reference_type](spec)

    @staticmethod
    def _verify(spec, facts):

        discrepancies = []

        if facts["outcome"] != spec.expected_outcome:

            discrepancies.append({
                "field": "outcome",
                "expected": spec.expected_outcome,
                "observed": facts["outcome"],
            })

        if spec.expected_path_count is not None:

            actual_count = facts.get(
                "evidence_path_count"
            )

            if actual_count != spec.expected_path_count:

                discrepancies.append({
                    "field": "evidence_path_count",
                    "expected": spec.expected_path_count,
                    "observed": actual_count,
                })

        if spec.expected_products:

            expected = sorted(spec.expected_products)
            observed = sorted(facts.get("products", []))

            if expected != observed:

                discrepancies.append({
                    "field": "products",
                    "expected": expected,
                    "observed": observed,
                })

        if spec.expected_asset_classes:

            expected = sorted(spec.expected_asset_classes)

            observed = sorted(
                facts.get("asset_classes", [])
            )

            if expected != observed:

                discrepancies.append({
                    "field": "asset_classes",
                    "expected": expected,
                    "observed": observed,
                })

        if spec.expected_evidence_products:

            expected = sorted(
                spec.expected_evidence_products
            )

            observed = sorted({
                path["product_name"]
                for path in facts.get("evidence_paths", [])
            })

            if expected != observed:

                discrepancies.append({
                    "field": "evidence_products",
                    "expected": expected,
                    "observed": observed,
                })

        return discrepancies


    def generate_for_scenario(self, scenario):

        if (
                scenario.category
                != EvaluationCategory.ANSWER_QUALITY
        ):
            raise ValueError(
                "Architectural capability scenarios "
                "require lifecycle evaluation."
            )

        if not scenario.reference_type:
            raise ValueError(
                f"Missing reference type for "
                f"{scenario.scenario_id}"
            )

        # Compatibility with the original offline service.
        legacy_outcomes = {
            "holdings_identified":
                "holdings_available",

            "exposures_identified":
                "exposures_available",

            "quantitative_data_unavailable":
                "quantitative_unavailable",
        }

        legacy_expected = legacy_outcomes.get(
            scenario.expected_outcome,
            scenario.expected_outcome,
        )

        spec = ReferenceSpec(
            scenario_id=scenario.scenario_id,
            knowledge_state=scenario.knowledge_state.value,
            question=scenario.question,
            reference_type=scenario.reference_type,
            customer_id=scenario.customer_id,
            expected_outcome=legacy_expected,
            asset_class=scenario.asset_class,
            expected_path_count=scenario.expected_path_count,
            expected_products=scenario.expected_products,
            expected_asset_classes=(
                scenario.expected_asset_classes
            ),
            customer_query=scenario.customer_query,
            expected_evidence_products=(
                scenario.expected_evidence_products
            ),
        )

        record = self.generate(spec)

        canonical_outcomes = {
            value: key
            for key, value in legacy_outcomes.items()
        }

        observed = canonical_outcomes.get(
            record["observed_outcome"],
            record["observed_outcome"],
        )

        record["expected_outcome"] = (
            scenario.expected_outcome
        )

        record["observed_outcome"] = observed

        record["reference_facts"]["outcome"] = observed

        record["curated_expectations"] = asdict(scenario)

        record["category"] = scenario.category.value

        record["required_claims"] = list(
            scenario.required_claims
        )

        record["forbidden_claims"] = list(
            scenario.forbidden_claims
        )

        record["explanation_required"] = (
            scenario.explanation_required
        )

        for discrepancy in record["discrepancies"]:

            if discrepancy["field"] == "outcome":

                for field in ("expected", "observed"):

                    value = discrepancy[field]

                    discrepancy[field] = (
                        canonical_outcomes.get(value, value)
                    )

        record["reference_schema_version"] = "1.1.0"

        # Recalculate identity after adding catalog metadata.
        record.pop("reference_id", None)
        record.pop("generated_at", None)

        canonical_record = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        )

        record["reference_id"] = sha256(
            canonical_record.encode("utf-8")
        ).hexdigest()

        record["generated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        return record

    def _customer_resolution_reference(self, spec):

            if not spec.customer_query:
                raise ValueError(
                    "Customer resolution requires a query."
                )

            tools = KnowledgeTools(self.knowledge)

            response = tools.execute(
                "resolve_customer",
                {"query": spec.customer_query},
            )

            if response["status"] != "success":
                raise RuntimeError(
                    response.get(
                        "message",
                        "Customer resolution failed."
                    )
                )

            result = response["result"]

            resolution_status = result["resolution_status"]

            outcomes = {
                "resolved": "customer_found",
                "ambiguous": "customer_ambiguous",
                "not_found": "customer_not_found",
            }

            if resolution_status not in outcomes:
                raise ValueError(
                    f"Unexpected resolution status: "
                    f"{resolution_status}"
                )

            return {
                "outcome": outcomes[resolution_status],
                "customer_query": spec.customer_query,
                "customer_found": (
                        resolution_status == "resolved"
                ),
                "resolution_status": resolution_status,
                "resolution_result": result,
                "limitations": [
                    "Resolution is limited to the loaded snapshot.",
                    "No match does not prove a person does not exist.",
                ],
            }

    def generate(self, spec):

        if spec.knowledge_state != self.snapshot.knowledge_state:

            raise ValueError(
                "Scenario knowledge state does not match "
                "the supplied snapshot."
            )


        self._ensure_snapshot_unchanged()

        facts = self._retrieve_reference(spec)

        discrepancies = self._verify(spec, facts)

        self._ensure_snapshot_unchanged()

        record = {
            "reference_schema_version": (
                REFERENCE_SCHEMA_VERSION
            ),
            "scenario_id": spec.scenario_id,
            "knowledge_state": spec.knowledge_state,
            "question": spec.question,
            "snapshot": self._snapshot_metadata(),
            "curated_expectations": asdict(spec),
            "expected_outcome": spec.expected_outcome,
            "observed_outcome": facts["outcome"],
            "reference_facts": facts,
            "verification_status": (
                "VERIFIED"
                if not discrepancies
                else "DISCREPANCY"
            ),
            "discrepancies": discrepancies,
        }

        # Temporary serialization diagnostics
        print(
            "\nGenerating reference:",
            spec.scenario_id,
        )



        canonical_record = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        )

        canonical_record = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        )

        record["reference_id"] = sha256(
            canonical_record.encode("utf-8")
        ).hexdigest()

        record["generated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        return record


