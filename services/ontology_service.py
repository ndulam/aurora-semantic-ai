
from rdflib import Namespace, RDF, RDFS, OWL, URIRef
from rdflib.collection import Collection


AW = Namespace("https://example.org/aurora#")


class OntologyService:

    def __init__(self, graph):

        self.graph = graph

    @staticmethod
    def local_name(uri):

        return str(uri).rsplit(
            "#", 1
        )[-1].rsplit(
            "/", 1
        )[-1]

    def _domain_entities(self, entity_type):

        return sorted(
            {
                entity
                for entity in self.graph.subjects(
                RDF.type,
                entity_type
            )
                if isinstance(entity, URIRef)
                   and str(entity).startswith(str(AW))
            },
            key=str
        )

    def _values(self, subject, predicate):

        return sorted(
            {
                str(value)
                for value in self.graph.objects(
                subject,
                predicate
            )
            }
        )

    def _names(self, subject, predicate):

        return [
            self.local_name(value)
            for value in self._values(
                subject,
                predicate
            )
        ]

    def get_metadata(self):

        ontologies = []

        for ontology in sorted(
                set(
                    self.graph.subjects(
                        RDF.type,
                        OWL.Ontology
                    )
                ),
                key=str
        ):

            ontologies.append({
                "ontology_iri": str(ontology),
                "version_iri": self._values(
                    ontology,
                    OWL.versionIRI
                ),
                "version_info": self._values(
                    ontology,
                    OWL.versionInfo
                ),
                "comments": self._values(
                    ontology,
                    RDFS.comment
                )
            })

        return {
            "namespace": str(AW),
            "ontologies": ontologies
        }

    def get_classes(self):

        classes = []

        for entity in self._domain_entities(
                OWL.Class
        ):

            parents = sorted(
                {
                    self.local_name(parent)
                    for parent in self.graph.objects(
                    entity,
                    RDFS.subClassOf
                )
                    if isinstance(parent, URIRef)
                }
            )

            classes.append({
                "class": self.local_name(entity),
                "uri": str(entity),
                "definition": " | ".join(
                    self._values(
                        entity,
                        RDFS.comment
                    )
                ),
                "superclasses": parents
            })

        return classes

    def get_class_hierarchy(self):

        relationships = []

        for entity in self._domain_entities(
                OWL.Class
        ):

            for parent in self.graph.objects(
                    entity,
                    RDFS.subClassOf
            ):

                if not isinstance(parent, URIRef):

                    continue

                relationships.append({
                    "child": self.local_name(entity),
                    "parent": self.local_name(parent),
                    "child_uri": str(entity),
                    "parent_uri": str(parent)
                })

        return sorted(
            relationships,
            key=lambda item: (
                item["parent"],
                item["child"]
            )
        )

    def _get_properties(self, property_type):

        properties = []

        for entity in self._domain_entities(
                property_type
        ):

            properties.append({
                "property": self.local_name(entity),
                "uri": str(entity),
                "domain": self._names(
                    entity,
                    RDFS.domain
                ),
                "range": self._names(
                    entity,
                    RDFS.range
                ),
                "definition": " | ".join(
                    self._values(
                        entity,
                        RDFS.comment
                    )
                )
            })

        return properties

    def get_object_properties(self):

        return self._get_properties(
            OWL.ObjectProperty
        )

    def get_data_properties(self):

        return self._get_properties(
            OWL.DatatypeProperty
        )

    def get_property_chains(self):

        chains = []

        for target, head in self.graph.subject_objects(
                OWL.propertyChainAxiom
        ):

            if not str(target).startswith(str(AW)):

                continue

            members = list(
                Collection(self.graph, head)
            )

            premises = [
                self.local_name(member)
                for member in members
            ]

            conclusion = self.local_name(target)

            chains.append({
                "premises": premises,
                "conclusion": conclusion,
                "conclusion_uri": str(target),
                "expression": (
                        " ∘ ".join(premises)
                        + " ⇒ "
                        + conclusion
                )
            })

        return sorted(
            chains,
            key=lambda item: (
                item["conclusion"],
                item["premises"]
            )
        )

    def get_statistics(self):

        return {
            "classes": len(
                self.get_classes()
            ),
            "object_properties": len(
                self.get_object_properties()
            ),
            "data_properties": len(
                self.get_data_properties()
            ),
            "property_chains": len(
                self.get_property_chains()
            ),
            "subclass_relationships": len(
                self.get_class_hierarchy()
            )
        }
