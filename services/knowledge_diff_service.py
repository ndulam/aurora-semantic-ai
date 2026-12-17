from rdflib import Namespace
from rdflib.compare import to_canonical_graph


AW = Namespace("https://example.org/aurora#")


class KnowledgeDiffService:

    BUSINESS_PREDICATES = {
        AW.customerHasExposureTo,
        AW.portfolioHasExposureTo,
    }

    @staticmethod
    def canonical_triples(graph):

        return set(
            to_canonical_graph(graph)
        )

    @staticmethod
    def local_name(term):

        return str(term).rsplit(
            "#", 1
        )[-1].rsplit("/", 1)[-1]

    @classmethod
    def serialize_triples(cls, triples):

        return [
            {
                "subject": str(subject),
                "predicate": str(predicate),
                "object": str(obj),
            }
            for subject, predicate, obj
            in sorted(
                triples,
                key=lambda triple: tuple(
                    str(term) for term in triple
                )
            )
        ]

    @classmethod
    def describe_delta(cls, before, after):

        added = after - before

        removed = before - after

        return {
            "before_count": len(before),
            "after_count": len(after),
            "added_count": len(added),
            "removed_count": len(removed),
            "added": cls.serialize_triples(added),
            "removed": cls.serialize_triples(removed),
        }

    @classmethod
    def business_exposures(cls, graph):

        return {
            triple
            for triple in graph
            if triple[1] in cls.BUSINESS_PREDICATES
        }

    @classmethod
    def exposure_paths(cls, graph):

        paths = {}

        for customer, portfolio in (
                graph.subject_objects(
                    AW.ownsPortfolio
                )
        ):

            for product in graph.objects(
                    portfolio,
                    AW.holdsProduct
            ):

                for asset in graph.objects(
                        product,
                        AW.providesExposureTo
                ):

                    key = (
                        customer,
                        asset
                    )

                    paths.setdefault(
                        key,
                        set()
                    ).add(
                        (portfolio, product)
                    )

        return paths

    @classmethod
    def compare_evidence(cls, before, after):

        before_paths = cls.exposure_paths(
            before
        )

        after_paths = cls.exposure_paths(
            after
        )

        changes = []

        keys = (
                set(before_paths)
                | set(after_paths)
        )

        for customer, asset in sorted(
                keys,
                key=lambda key: tuple(
                    str(term) for term in key
                )
        ):

            old = before_paths.get(
                (customer, asset),
                set()
            )

            new = after_paths.get(
                (customer, asset),
                set()
            )

            if old == new:

                continue

            changes.append({
                "customer": cls.local_name(
                    customer
                ),
                "asset_class": cls.local_name(
                    asset
                ),
                "before_path_count": len(old),
                "after_path_count": len(new),
                "added_paths": [
                    {
                        "portfolio": cls.local_name(p),
                        "product": cls.local_name(f),
                    }
                    for p, f in sorted(new - old)
                ],
                "removed_paths": [
                    {
                        "portfolio": cls.local_name(p),
                        "product": cls.local_name(f),
                    }
                    for p, f in sorted(old - new)
                ],
            })

        return changes

    @classmethod
    def compare(cls, before_service, after_service):

        before_asserted = cls.canonical_triples(
            before_service.asserted
        )

        after_asserted = cls.canonical_triples(
            after_service.asserted
        )

        before_reasoned = cls.canonical_triples(
            before_service.reasoned
        )

        after_reasoned = cls.canonical_triples(
            after_service.reasoned
        )

        # Compute inferred triples using the original
        # graphs, before independently canonicalizing.
        before_inferred = {
            triple
            for triple in before_service.reasoned
            if triple not in before_service.asserted
        }

        after_inferred = {
            triple
            for triple in after_service.reasoned
            if triple not in after_service.asserted
        }

        # Exclude blank-node statements from the
        # inferred-delta report to avoid comparing
        # unstable blank-node identifiers.
        from rdflib import BNode

        before_inferred = {
            triple
            for triple in before_inferred
            if not any(
                isinstance(term, BNode)
                for term in triple
            )
        }

        after_inferred = {
            triple
            for triple in after_inferred
            if not any(
                isinstance(term, BNode)
                for term in triple
            )
        }

        return {
            "asserted_changes": cls.describe_delta(
                before_asserted,
                after_asserted
            ),

            "reasoned_changes": cls.describe_delta(
                before_reasoned,
                after_reasoned
            ),

            "named_inferred_changes": cls.describe_delta(
                before_inferred,
                after_inferred
            ),

            "business_exposure_changes":
                cls.describe_delta(
                    cls.business_exposures(
                        before_service.reasoned
                    ),
                    cls.business_exposures(
                        after_service.reasoned
                    )
                ),

            "evidence_changes": cls.compare_evidence(
                before_service.asserted,
                after_service.asserted
            ),
        }