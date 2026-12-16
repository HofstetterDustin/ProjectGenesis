from knowledge import KnowledgeBase
from teacher import Teacher
from reasoner import Reasoner
from source_manager import SourceManager
from evidence import Evidence
from entity_manager import EntityManager

class AI:

    def __init__(self):
        self.sources = SourceManager()
        self.evidence = Evidence()
        self.current_source = "Dustin"
        self.entities = EntityManager()
        self.reasoner = Reasoner(self.entities)
        self.memory = KnowledgeBase()
        self.memory.update_fact_scopes(self.entities.entities)
        self.teacher = Teacher()
        
    def process(self, sentence, mode="discussion"):

        sentence = sentence.strip()
        question = sentence.lower()
        #Question pattern: Is/Are [subject] a/an [category]?
        if question.startswith("is ") or question.startswith("are "):
            words = question.rstrip("?").split()
            if words[0] == "is":
                subject_start = 1
            else:
                subject_start = 1
            #Locate the article separating subject and category.
            for index in range(subject_start + 1, len(words)):
                if words[index] in ("a", "an"):
                    subject = " ".join(words[subject_start:index])
                    object_name = " ".join(words[index + 1:])
                    if subject and object_name:
                        return self.answer_yes_no(
                            subject,
                            "is_a",
                            object_name
                        )
            return "I don't know how to interpret that question."
        # Question pattern: What do we know about [subject]?
        if question.startswith("why is "):
            claim = sentence[7:].rstrip("?").strip()
            return self.explain(claim)
            
        # Question pattern: What do we know about [subject]?
        prefix = "what do we know about "
        
        if question.startswith(prefix):
            subject = sentence[len(prefix):].rstrip("?").strip().lower()
            
            if subject.startswith("a "):
                subject = subject[2:]
            elif subject.startswith("an "):
                subject = subject[3:]
            
            return self.ask(subject)
        
        # Question pattern: What is [subject]?
        if question.startswith("what is"):
            subject = (
                sentence[8:]
                .replace("?", "")
                .strip()
                .lower()
            )
            # Remove the article at the beginning.
            if subject.startswith("a "):
                subject = subject[2:]
                
            elif subject.startswith("an "):
                subject = subject[3:]
                
            return self.ask(subject)
        #Identify other common question formats.
        question_words = (
            "is", "are", "am", "do", "does", "did", "can", "could", "will", "would", "should", "has", "have", "had", "who", "what", "where", "when", "how", "which"
        )
        first_word = question.split()[0] if question.split() else ""
        #Precent unsupported questions from becoming stored knowledge.
        if sentence.endswith("?") or first_word in question_words:
            return (
                "I recognize this as a question, "
                "but I don't know how to answer it yet. "
                "I did not save it as knowledge."
            )

        # Otherwise, treat the input according to the current mode.
        if mode == "teaching":
            return self.teach(sentence)
            
        return self.discuss(sentence)

    #Yes/No/I don't know ability to answer questions.
    def answer_yes_no(self, subject, relationship, object_name):
        subject_id = self.entities.get_entity_id(subject)
        object_id = self.entities.get_entity_id(object_name)
        #Check whether both entities exist.
        if subject_id is None or object_id is None:
            return "I don't know."
        #Check directly stored knowledge.
        if self.memory.check_fact(subject_id, relationship, object_id):
            return "Yes."
        #Check for a directly stored contradiction.
        opposite_relationships = {
            "is_a": "is_not_a",
            "is_not_a" : "is_a" ,
            "can" : "can_not" ,
            "can_not" : "can"
        }
        opposite = opposite_relationships.get(relationship)
        if opposite and self.memory.check_fact(
            subject_id, opposite, object_id
        ):
            return "No."
        #Check conclusions produced by the reasoner.
        inferred = self.reasoner.infer(self.memory.facts)
        for fact in inferred:
            if(
                fact["subject_id"] == subject_id
                and fact["relationship"] == relationship
                and fact["object_id"] == object_id
            ):
                return "Yes."
        return "I don't know."
        
    def ask(self, subject):

        subject_id = self.entities.get_entity_id(subject)
        
        if subject_id is None:
            return "I don't know, no _id. | ask() ai.py"
            
        #Contains the facts associated with the subject
        facts = self.memory.find_facts(subject_id)
        
        #Contains the complete collection of stored facts for trace relationships between entities.
        all_facts = self.memory.facts
        
        #Gives the reasoner the stored facts & receives a separate collection of conclusions.
        inferred = self.reasoner.infer(all_facts)
        
        facts.extend(
            [
                fact
                for fact in inferred
                if fact["subject_id"] == subject_id
            ]
        )

        if not facts:
            return "I don't know, no facts. (ai.py)"

        answers = []

        for fact in facts:
            
            subject_id = fact["subject_id"]
            relationship = fact["relationship"]
            object_id = fact["object_id"]
                        
            subject = self.entities.get_entity_name(subject_id)
            object_name = self.entities.get_entity_name(object_id)

            source = fact.get("source", "Unknown")
            confidence = fact.get("confidence", 0)
            scope = fact.get("scope", "unspecified")
            
            #Retrieves the source's reliability and calculates the evidence score.
            source_info = self.sources.get_source(source)
            if source_info:
                reliability = source_info["reliability"]
            else:
                reliability = 0.0
            
            evidence = self.evidence.calculate(
                confidence,
                reliability
            )
            
            sentence = self.format_fact(fact)
            
            answers.append(
                f"{sentence} "
                f"(Source: {source}, "
                f"Confidence: {confidence*100:.0f}%, "
                f"Reliability: {reliability*100:.0f}%, "
                f"Evidence: {evidence*100:.0f}%, "
                f"Scope: {scope})"
            )
        return "\n\n".join(answers)

    def format_fact(self, fact):
        subject_id = fact["subject_id"]
        relationship = fact["relationship"]
        object_id = fact["object_id"]
        
        subject = self.entities.get_entity_name(subject_id)
        object_name = self.entities.get_entity_name(object_id)
        
        scope = fact.get("scope", "unspecified")
        entity = self.entities.get_entity(subject)
        
        if relationship == "is_a":
            article = "an" if object_name[0].lower() in "aeiou" else "a"
            subject_article = "an" if subject[0].lower() in "aeiou" else "a"
            
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} is {article} {object_name}."
            else:
                return f"{subject_article.capitalize()} {subject} is {article} {object_name}."
        elif relationship == "is_not_a":
            article = "an" if object_name[0].lower() in "aeiou" else "a"
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} is not {article} {object_name}."
            else:
                return f"A {subject} is not {article} {object_name}."
        elif relationship == "has":
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} has {object_name}."
            else:
                return f"A {subject} has {object_name}."
        elif relationship == "has_property":
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} is {object_name}."
            elif scope == "category_possible":
                return f"A {subject} may be {object_name}."
            else:
                return f"A {subject} is {object_name}."
        elif relationship == "has_not":
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} has not {object_name}."
            else:
                return f"A {subject} has not {object_name}."
        elif relationship == "can":
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} can {object_name}."
            else:
                return f"A {subject} can {object_name}."
        elif relationship == "can_not":
            if entity and entity.get("entity_class") == "individual":
                return f"{subject.capitalize()} cannot {object_name}."
            else:
                return f"A {subject} cannot {object_name}."
        else:
            return f"{subject} {relationship} {object_name}."
        
    def explain(self, claim):
        
        words = claim.lower().strip().split()
        
        # Remove an article before the subject, such as "a" or "an".
        if words and words[0] in ("a", "an"):
            words = words[1:]
            
        #Recognize claims such as "Rex an animal".
        if len(words) < 2:
            return "I cannot explain that claim yet."
            
        subject = words[0]
        if len(words) >= 3 and words[1] == "not":
            relationship = "is_not_a"
            object_name = " ".join(words[2:])
        else:
            relationship = "is_a"
            object_name = " ".join(words[1:])
        
        subject_id = self.entities.get_entity_id(subject)
        object_id = self.entities.get_entity_id(object_name)
        
        if subject_id is None or object_id is None:
            return "I don't know enough to explain that claim."
        
        #Find directly stored knowledge first.
        all_facts = self.memory.facts
        
        for fact in all_facts:
            if (
                fact["subject_id"] == subject_id
                and fact["relationship"] == relationship
                and fact["object_id"] == object_id
            ):
                fact_subject = self.entities.get_entity_name(fact["subject_id"])
                fact_object = self.entities.get_entity_name(fact["object_id"])
                
                sentence = self.format_fact(fact)
                
                # Retrieve confidence and source reliability.
                confidence = fact.get("confidence", 0)
                source_name = fact.get("source", "Unknown")
                source_record = self.sources.get_source(source_name)
                
                reliability = (
                    source_record.get("reliability", 0)
                    if source_record else 0
                )
                
                # Calculate evidence strength.
                evidence_strength = self.evidence.calculate(
                    confidence, 
                    reliability
                )
                
                return (
                    f"{sentence}\n\n"
                    f"Fact ID: {fact['fact_id']}\n"
                    f"Source: {source_name}\n"
                    f"Confidence: {confidence * 100:.0f}%\n"
                    f"Source Reliability: {reliability * 100:.0f}%\n"
                    f"Evidence Strength: {evidence_strength * 100:.0f}%\n"
                    f"This is directly stored knowledge."
                )
                
        # If no direct fact exists, look for an inferred conclusion.
        inferred = self.reasoner.infer(all_facts)
        
        conclusion = None
                
        for fact in inferred:
            if (
                fact["subject_id"] == subject_id
                and fact["relationship"] == "is_a"
                and fact["object_id"] == object_id
            ):
                conclusion = fact
                break
                
        if conclusion is None:
            known_facts = []
            
            for fact in all_facts:
                if fact["subject_id"] == subject_id:
                    known_facts.append(fact)
                    
            response = [
                f"PG26 cannot establish that {subject.capitalize()} "
                f"is {object_name}."
            ]
            
            if known_facts:
                response.append(
                    f"\nPG26 does have the following knowledge "
                    f"about {subject.capitalize()}:"
                )
                
                for fact in known_facts:
                    # Retrieve confidence and source reliability.
                    confidence = fact.get("confidence", 0)
                    source_name = fact.get("source", "Unknown")
                    source_record = self.sources.get_source(source_name)
                    
                    reliability = (
                        source_record.get("reliability", 0)
                        if source_record else 0
                    )
                    
                    # Calculate evidence strength.
                    evidence_strength = self.evidence.calculate(
                        confidence,
                        reliability
                    )
                    
                    response.append(
                        f"- {self.format_fact(fact)}\n"
                        f"- Fact ID: {fact['fact_id']}\n"
                        f"- Source: {source_name}\n"
                        f"- Confidence: {confidence * 100:.0f}%,\n"
                        f"- Source Reliability: {reliability * 100:.0f}%,\n"
                        f"- Evidence Strength: {evidence_strength * 100:.0f}%\n"
                    )
            else:
                response.append(
                    "\nPG26 has no directly stored facts about "
                    f"{subject.capitalize()}."
                )
                
            response.append(
                "\nKnowledge Type: unverified"
                "\nStatus: No supporting evidence establishes "
                "the requested conclusion."
            )
            
            return "\n".join(response)

        # Retrieve the original facts supporting the conclusion.   
        supporting_ids = conclusion.get("because", [])
        supporting_facts = []
        missing_fact_ids = []
        
        for fact_id in supporting_ids:
            found_fact = None
            
            for fact in all_facts:
                if fact.get("fact_id") == fact_id:
                    found_fact = fact
                    break
        
            if found_fact is not None:
                supporting_facts.append(found_fact)
            else:
                missing_fact_ids.append (fact_id)
            
        # Check whether any supporting facts are missing.
        if missing_fact_ids:
            missing_list = ", ".join(
                str(fact_id) for fact_id in missing_fact_ids
            )
            
            return (
                "PG26 cannot fully validate this inference.\n\n"
                f"Missing supporting Fact ID(s): {missing_list}\n"
                "Knowledge Type: incomplete evidence\n"
                "Status: One or more supporting facts could not be found."
            )
            
        if not supporting_facts:
            return (
                "PG26 cannot validate this inference.\n\n"
                "Knowledge Type: incomplete evidence\n"
                "Status: No supporting facts were available."
            )

        # Check supporting facts for contradictory evidence.
        conflicting_facts = []
        
        for fact in supporting_facts:
            conflicts = self.memory.find_conflicts(
                fact["subject_id"],
                fact["relationship"],
                fact["object_id"]
            )
            
            for conflict in conflicts:
                conflicting_facts.append((fact, conflict))
                
        # Reject an inference when supporting evidence is contradicted.
        if conflicting_facts:
            conflict_messages = []
        
            for fact, conflict in conflicting_facts:
                
                original_sentence = self.format_fact(fact)
                conflicting_sentence = self.format_fact(conflict)
                
                #Calculate evidence for the supporting fact.
                confidence = fact.get("confidence", 0)  
                source_name = fact.get("source", "Unknown")
                source_record = self.sources.get_source(source_name)
                
                reliability = (
                    source_record.get("reliability", 0)
                    if source_record else 0
                )
                
                evidence_strength = self.evidence.calculate(
                    confidence,
                    reliability
                )   
                
                #Calculate evidence for the contradictory fact.
                conflict_confidence = conflict.get("confidence", 0) 
                conflict_source = conflict.get("source", "Unknown")
                conflict_record = self.sources.get_source(conflict_source)

                conflict_reliability = (
                    conflict_record.get("reliability", 0)
                    if conflict_record else 0
                )
                
                conflict_evidence = self.evidence.calculate(
                    conflict_confidence,
                    conflict_reliability
                )   
                                
                conflict_messages.append(
                    f"{original_sentence}\n"
                    f"Supporting Fact ID: {fact['fact_id']}\n"
                    f"Source: {source_name}\n"
                    f"Confidence: {confidence * 100:.0f}%\n"
                    f"Source Reliability: {reliability * 100:.0f}%\n"
                    f"Evidence Strength: {evidence_strength * 100:.0f}%\n"
                    f"Contradictory Evidence: {conflicting_sentence}\n"
                    f"Conflicting Fact ID: {conflict['fact_id']}\n"
                    f"Source: {conflict_source}\n"
                    f"Confidence: {conflict_confidence * 100:.0f}%\n"
                    f"Source Reliability: {conflict_reliability * 100:.0f}%\n"
                    f"Evidence Strength: {conflict_evidence * 100:.0f}%\n\n"
                )
                
            return (
                "PG26 cannot validate this inference because "
                "contradictory evidence was found.\n\n"
                + "\n\n".join(conflict_messages)
                + "\n\nKnowledge Type: Conflicting evidence\n"
                "Status: Inference validation failed."
            )
        
        # Format the supporting facts for the user.
        explanation = []
        
        for fact in supporting_facts:
            sentence = self.format_fact(fact)
            
            # Retrieve confidence and source reliability.
            confidence = fact.get("confidence", 0)
            source_name = fact.get("source", "Unknown")
            source_record = self.sources.get_source(source_name)
            
            reliability = (
                source_record.get("reliability", 0)
                if source_record else 0
            )
            
            # Calculate evidence strength.
            evidence_strength = self.evidence.calculate(
                confidence,
                reliability
            )
            
            explanation.append(
                f"{sentence}\n"
                f"Fact ID: {fact['fact_id']}\n"
                f"Source: {source_name}\n"
                f"Confidence: {confidence * 100:.0f}%\n"
                f"Source Reliability: {reliability * 100:.0f}%\n"
                f"Evidence Strength: {evidence_strength * 100:.0f}%"
            )

        chain = []
        
        for fact in supporting_facts:
            sentence = self.format_fact(fact)
            chain.append(
                f"Fact {fact['fact_id']}: {sentence}"
            )
        chain.append(
            f"Conclusion: {subject.capitalize()} is {object_name}."
        )
        explanation.append(
            "Reasoning chain:\n\n" +
            "\n    ↓\n".join(chain)
        )
        
        #Explain how two supporting facts connect.
        connected = (
            bool(supporting_facts)
            and supporting_facts[0]["relationship"] == "is_a"
            and supporting_facts[-1]["relationship"]== "is_a"
            and supporting_facts[0]["subject_id"] == conclusion["subject_id"]
            and supporting_facts[-1]["object_id"] == conclusion["object_id"]
        )
        
        #Verify that every fact connects to the next fact.
        if connected:
            for index in range(len(supporting_facts) -1):
                current_fact = supporting_facts[index]
                next_fact = supporting_facts[index + 1]
                
                if (
                    current_fact["relationship"] != "is_a"
                    or next_fact["relationship"] != "is_a"
                    or current_fact["object_id"] != next_fact["subject_id"]
                ):
                    connected = False
                    break
                
        # Reject an inference when the reasoning chain is invalid.
        if not connected:
            return (
                "PG26 cannot validate this inference.\n\n"
                "Knowledge Type: invalid inference\n"
                "Status: Supporting facts do not form "
                "a valid reasoning chain."
            )
            
        if connected:
            fact_sentences = []
            
            for fact in supporting_facts:
                sentence = self.format_fact(fact).rstrip(".")
                fact_sentences.append(sentence)
                
            if len(fact_sentences) == 1:
                reason = fact_sentences[0]
                
            elif len(fact_sentences) == 2:
                reason = (
                    f"{fact_sentences[0]}, and "
                    f"{fact_sentences[1][0].lower() + fact_sentences[1][1:]}"
                )
                
            else:
                middle_sentences = [
                    sentence[0].lower() + sentence[1:]
                    for sentence in fact_sentences[1:-1]
                ]
                
                final_sentence = (
                    fact_sentences[-1][0].lower()
                    + fact_sentences[-1][1:]
                )
                
                reason = (
                    fact_sentences[0]
                    + ", "
                    + ", ".join(middle_sentences)
                    + ", and "
                    + final_sentence
                )
                
            explanation.append(
                f"PG26 reached this conclusion because {reason}."
            )
        
        explanation.append(
            f"Therefore, PG26 infers that {subject.capitalize()} is {object_name}."
        )
        
        # Identify the nature and origin of the conclusion.
        confidence = conclusion.get("confidence", 0)
        source_name = conclusion.get("source", "Unknown")
        source_record = self.sources.get_source(source_name)
        
        reliability = (
            source_record.get("reliability", 0)
            if source_record else 0
        )
        
        evidence_strength = self.evidence.calculate(confidence, reliability)
        
        explanation.append(
            f"Knowledge Type: {conclusion.get('type', 'Unknown')}\n"
            f"Source: {source_name}\n"
            f"Confidence: {confidence * 100:.0f}%\n"
            f"Source Reliability: {reliability * 100:.0f}%\n"
            f"Evidence Strength: {evidence_strength * 100:.0f}%\n"
            "This conclusion was derived by PG26, "
            "not directly taught as a fact."
        )
        return "\n\n".join(explanation)
            
    def teach(self, sentence):

        fact = self.teacher.parse(sentence)

        if fact is None:
            return "I don't understand. | teach() ai.py"

        subject, relationship, object = fact
        
        #Determin entity classification from the original sentence.
        words = sentence.lower().strip().rstrip(".").split()
        
        # Ensure both entities exist before classifying them.
        self.entities.add_entity(subject)
        self.entities.add_entity(object)
        
        if relationship == "is_a":
            
            is_index = words.index("is")
            subject_words = words[:is_index]
            
            if subject_words and subject_words[0] in ("a", "an"):
                self.entities.set_entity_class(subject, "category")
            else:
                self.entities.set_entity_class(subject, "individual")
                
            self.entities.set_entity_class(object, "category")
        
        # Determin the scope of the fact.
        if relationship == "is_a":
            scope = "category_membership"
        
        elif relationship == "has_property":
            entity = self.entities.get_entity(subject)
            
            if entity and entity.get("entity_class") == "category":
                scope = "category_possible"
            else:
                scope = "individual"
        
        elif relationship in ("can", "can_not"):
            entity = self.entities.get_entity(subject)
            
            if entity and entity.get("entity_class") == "category":
                scope = "category_capability"
            elif entity and entity.get("entity_class") == "individual":
                scope = "individual_capability"
            else:
                scope = "unspecified"
                
        else:
            scope = "unspecified"
        
        subject_id = self.entities.get_entity_id(subject)
        object_id = self.entities.get_entity_id(object)
        
        conflict = self.memory.find_conflict(
            subject_id,
            relationship,
            object_id
        )
        
        if conflict:
            
            existing_subject = self.entities.get_entity_name(
                conflict["subject_id"]
            )
                
            existing_object = self.entities.get_entity_name(
                conflict["object_id"]
            )
                
            return (
                "I found conflicting knowledge.(ai.py L100)\n"
                f"Existing: {existing_subject} "
                f"{conflict['relationship']} "
                f"{existing_object}\n"
                f"Source: {conflict['source']}"
            )
            
       
        added = self.memory.add_fact(
            subject_id,
            relationship,
            object_id,
            source=self.current_source,
            confidence=1.0,
            fact_type="learned",
            scope=scope
        )
        
        if added:
            return "I learned something new." 
            
        return "I already know this."
      
    def discuss(self, sentence):
        # Interpret the statement.
        fact = self.teacher.parse(sentence)
        if fact is None:
            return "I don't understand that statement yet."
        subject, relationship, object = fact
        
        # Find the entities.
        subject_id = self.entities.get_entity_id(subject)
        object_id = self.entities.get_entity_id(object)
        
        # PG26 cannot evale unknown entities yet.
        if subject_id is None or object_id is None:
            return "I don't have enugh knowledge to evaluate that statement."
            
        #Check whether the statement agrees with existing knowledge.
        if self.memory.check_fact(
            subject_id,
            relationship,
            object_id
        ):
            return (
                "I agree with that statement.\n"
                "It is consistent with my existing knowledge.\n"
                "Source: Existing knowledge."
            )
        #Look for an existing contradictory fact
        conflict = self.memory.find_conflict(
            subject_id,
            relationship,
            object_id
        )
        if conflict:
            existing_subject = self.entities.get_entity_name(
                conflict["subject_id"]
            )
            existing_object = self.entities.get_entity_name(
                conflict["object_id"]
            )
            return (
                "I disagree with that statement.\n"
                f"My knowledge indicates: {existing_subject} "
                f"{conflict['relationship']} "
                f"{existing_object}.\n"
                f"Source: {conflict['source']}"
            )
        return "I don't currently have enough knowledge to evaluate that statement."
                
        
        
        