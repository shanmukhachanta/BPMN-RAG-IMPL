"""
Camunda Workflow Generator using RAG
Combines ChromaDB retrieval with Ollama LLM for BPMN XML generation
"""

import ollama
from typing import Dict, Any, List, Optional
from chromadb_manager import CamundaChromaDBManager
from prompt_templates import (
    SYSTEM_PROMPT,
    create_workflow_prompt,
    format_context_documents
)
import re
import os
from datetime import datetime


class CamundaWorkflowGenerator:
    """
    RAG-based workflow generator for Camunda BPMN XML
    """

    def __init__(
        self,
        llm_model: str = "llama3.1",
        embedding_model: str = "nomic-embed-text",
        db_manager: Optional[CamundaChromaDBManager] = None
    ):
        """
        Initialize the workflow generator

        Args:
            llm_model: Ollama model for text generation
            embedding_model: Ollama model for embeddings
            db_manager: Optional ChromaDB manager instance
        """
        self.llm_model = llm_model
        self.embedding_model = embedding_model

        # Initialize or use provided DB manager
        if db_manager is None:
            self.db_manager = CamundaChromaDBManager(
                embedding_model=embedding_model
            )
        else:
            self.db_manager = db_manager

        print(f"Initialized Workflow Generator")
        print(f"LLM Model: {llm_model}")
        print(f"Embedding Model: {embedding_model}")

    def _extract_elements_from_request(self, user_request: str) -> Dict[str, Any]:
        """
        Extract BPMN elements mentioned in user request

        Args:
            user_request: User's workflow description

        Returns:
            Dictionary with extracted element information
        """
        request_lower = user_request.lower()

        elements = {
            'user_task': 'user task' in request_lower or 'approval' in request_lower or 'form' in request_lower or 'input' in request_lower or 'enter' in request_lower,
            'service_task': 'service task' in request_lower or 'email' in request_lower or 'api' in request_lower or 'send' in request_lower,
            'script_task': 'script task' in request_lower or 'script' in request_lower,
            'gateway': 'gateway' in request_lower or 'decision' in request_lower or 'condition' in request_lower,
            'event': 'event' in request_lower or 'message' in request_lower or 'timer' in request_lower,
        }

        return {k: v for k, v in elements.items() if v}

    def _retrieve_relevant_docs(
        self,
        user_request: str,
        n_results: int = 10
    ) -> Dict[str, Any]:
        """
        Retrieve relevant documentation from ChromaDB
        
        CRITICAL: Always retrieves complete workflow and diagram docs first,
        then element-specific documentation
        
        Args:
            user_request: User's workflow description
            n_results: Number of documents to retrieve
            
        Returns:
            Query results from ChromaDB
        """
        # Extract elements to determine what to search for
        elements = self._extract_elements_from_request(user_request)
        
        all_results = {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
        
        # CRITICAL FIX: Always retrieve complete workflow and diagram docs first
        essential_docs_count = 2
        element_docs_count = n_results - essential_docs_count
        
        # Step 1: ALWAYS get complete workflow example
        try:
            complete_workflow_results = self.db_manager.query(
                query_text="complete workflow with bpmn diagram visual layout positioning",
                n_results=1
            )
            if complete_workflow_results['documents'] and complete_workflow_results['documents'][0]:
                all_results['documents'][0].extend(complete_workflow_results['documents'][0])
                all_results['metadatas'][0].extend(complete_workflow_results['metadatas'][0])
                all_results['distances'][0].extend(complete_workflow_results['distances'][0])
                print("✓ Retrieved complete workflow example")
        except Exception as e:
            print(f"⚠ Warning: Could not retrieve complete workflow example: {e}")
        
        # Step 2: ALWAYS get bpmn diagram documentation
        try:
            diagram_results = self.db_manager.query(
                query_text="bpmn diagram positioning layout visual shapes edges",
                n_results=1
            )
            if diagram_results['documents'] and diagram_results['documents'][0]:
                all_results['documents'][0].extend(diagram_results['documents'][0])
                all_results['metadatas'][0].extend(diagram_results['metadatas'][0])
                all_results['distances'][0].extend(diagram_results['distances'][0])
                print("✓ Retrieved bpmn diagram documentation")
        except Exception as e:
            print(f"⚠ Warning: Could not retrieve diagram documentation: {e}")
        
        # Step 3: Get element-specific documentation
        if elements:
            docs_per_element = max(1, element_docs_count // len(elements))
            
            for element_type in elements.keys():
                try:
                    results = self.db_manager.query_by_element_type(
                        query_text=user_request,
                        element_type=element_type,
                        n_results=docs_per_element
                    )
                    
                    if results['documents'] and results['documents'][0]:
                        all_results['documents'][0].extend(results['documents'][0])
                        all_results['metadatas'][0].extend(results['metadatas'][0])
                        all_results['distances'][0].extend(results['distances'][0])
                        print(f"✓ Retrieved {len(results['documents'][0])} docs for {element_type}")
                except Exception as e:
                    print(f"⚠ Error querying for {element_type}: {e}")
        else:
            try:
                general_results = self.db_manager.query(
                    query_text=user_request,
                    n_results=element_docs_count
                )
                if general_results['documents'] and general_results['documents'][0]:
                    all_results['documents'][0].extend(general_results['documents'][0])
                    all_results['metadatas'][0].extend(general_results['metadatas'][0])
                    all_results['distances'][0].extend(general_results['distances'][0])
                    print(f"✓ Retrieved {len(general_results['documents'][0])} general docs")
            except Exception as e:
                print(f"⚠ Error in general query: {e}")
        
        # Limit to n_results total
        if len(all_results['documents'][0]) > n_results:
            all_results['documents'][0] = all_results['documents'][0][:n_results]
            all_results['metadatas'][0] = all_results['metadatas'][0][:n_results]
            all_results['distances'][0] = all_results['distances'][0][:n_results]
        
        print(f"✓ Total documents retrieved: {len(all_results['documents'][0])}")
        
        return all_results

    def _call_llm(
        self,
        prompt: str,
        system_prompt: str = SYSTEM_PROMPT,
        temperature: float = 0.1
    ) -> str:
        """
        Call Ollama LLM with the given prompt

        Args:
            prompt: User prompt
            system_prompt: System prompt
            temperature: Sampling temperature

        Returns:
            LLM response
        """
        try:
            response = ollama.chat(
                model=self.llm_model,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': prompt}
                ],
                options={
                    'temperature': temperature,
                    'num_predict': 8192,
                    'top_p': 0.9,
                    'top_k': 40,
                    'repeat_penalty': 1.1,
                }
            )
            return response['message']['content']
        except Exception as e:
            print(f"❌ Error calling LLM: {e}")
            raise

    def _log_prompt(self, prompt: str, user_request: str) -> str:
        """
        Log the prompt sent to LLM to a file
        """
        log_dir = "prompt_logs"
        os.makedirs(log_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"prompt_{timestamp}.txt"
        log_filepath = os.path.join(log_dir, log_filename)

        with open(log_filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("PROMPT LOG\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"LLM Model: {self.llm_model}\n")
            f.write(f"User Request: {user_request}\n\n")
            f.write("=" * 80 + "\n")
            f.write("FULL PROMPT SENT TO LLM\n")
            f.write("=" * 80 + "\n\n")
            f.write(prompt)
            f.write("\n\n" + "=" * 80 + "\n")
            f.write("END OF PROMPT\n")
            f.write("=" * 80 + "\n")

        print(f"✓ Prompt logged to: {log_filepath}")
        return log_filepath

    def _extract_xml_from_response(self, response: str) -> str:
        """
        Extract XML from LLM response
        """
        response = re.sub(r'```xml\n?', '', response)
        response = re.sub(r'```\n?', '', response)

        xml_match = re.search(
            r'(<\?xml.*?</bpmn:definitions>|<bpmn:definitions.*?</bpmn:definitions>)',
            response,
            re.DOTALL
        )

        if xml_match:
            return xml_match.group(1).strip()

        return response.strip()

    def validate_workflow(self, xml_content: str) -> Dict[str, Any]:
        """
        Enhanced validation of generated BPMN XML
        
        Args:
            xml_content: BPMN XML to validate
            
        Returns:
            Validation results with detailed issues
        """
        issues = []

        # Check for required namespaces
        required_namespaces = [
            (r'xmlns:bpmn="http://www\.omg\.org/spec/BPMN/20100524/MODEL"', 
             'Missing or incorrect BPMN namespace'),
            (r'xmlns:zeebe="http://camunda\.org/schema/zeebe/1\.0"', 
             'Missing or incorrect Zeebe namespace (must be camunda.org not flowable.org)'),
            (r'xmlns:bpmndi="http://www\.omg\.org/spec/BPMN/20100524/DI"', 
             'Missing BPMNDI namespace'),
            (r'xmlns:dc="http://www\.omg\.org/spec/DD/20100524/DC"', 
             'Missing DC namespace'),
            (r'xmlns:di="http://www\.omg\.org/spec/DD/20100524/DI"', 
             'Missing DI namespace'),
        ]
        
        for pattern, error_msg in required_namespaces:
            if not re.search(pattern, xml_content):
                issues.append(error_msg)

        # Check for wrong namespaces
        if 'xmlns:zeebe="http://flowable.org' in xml_content:
            issues.append('CRITICAL: Using Flowable namespace - must use http://camunda.org/schema/zeebe/1.0')
        
        if re.search(r'xmlns="http://[^"]+"\s', xml_content):
            issues.append('Using xmlns without prefix (should be xmlns:bpmn=)')

        # Check for required elements
        required_elements = [
            (r'<bpmn:definitions', 'Missing <bpmn:definitions> element'),
            (r'<bpmn:process', 'Missing <bpmn:process> element'),
            (r'<bpmn:sequenceFlow', 'Missing <bpmn:sequenceFlow> in process section'),
            (r'<bpmndi:BPMNDiagram', 'Missing <bpmndi:BPMNDiagram> section'),
            (r'<bpmndi:BPMNPlane', 'Missing <bpmndi:BPMNPlane> wrapper'),
            (r'<dc:Bounds', 'Missing <dc:Bounds> elements'),
            (r'<di:waypoint', 'Missing <di:waypoint> elements'),
        ]
        
        for pattern, error_msg in required_elements:
            if not re.search(pattern, xml_content):
                issues.append(error_msg)

        # Check for user task requirements
        if '<bpmn:userTask' in xml_content:
            if '<zeebe:userTask' not in xml_content:
                issues.append('User task missing <zeebe:userTask /> element')
            if '<zeebe:assignmentDefinition' not in xml_content:
                issues.append('User task missing <zeebe:assignmentDefinition /> element')
            if '<bpmn:incoming>' not in xml_content or '<bpmn:outgoing>' not in xml_content:
                issues.append('User task missing flow references')

        # Check for service task requirements
        if '<bpmn:serviceTask' in xml_content:
            if '<zeebe:taskDefinition' not in xml_content:
                issues.append('Service task missing <zeebe:taskDefinition />')

        # Check for wrong capitalizations
        if 'dc:Waypoint' in xml_content:
            issues.append('Wrong: dc:Waypoint should be di:waypoint')

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'xml_length': len(xml_content)
        }

    def generate_workflow(
        self,
        user_request: str,
        n_context_docs: int = 10,
        temperature: float = 0.1,
        verbose: bool = True,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Generate BPMN workflow XML from user request using RAG with retry
        """
        for attempt in range(max_retries):
            if verbose and attempt > 0:
                print(f"\n⚠️  Retry attempt {attempt + 1}/{max_retries}...")

            if verbose and attempt == 0:
                print("\n" + "=" * 60)
                print("Camunda Workflow Generation Pipeline")
                print("=" * 60)
                print(f"\nUser Request: {user_request}\n")

            # Retrieve docs
            if verbose and attempt == 0:
                print("Step 1: Retrieving relevant documentation...")

            query_results = self._retrieve_relevant_docs(
                user_request=user_request,
                n_results=n_context_docs
            )

            if verbose and attempt == 0:
                print(f"\nRetrieved {len(query_results['documents'][0])} relevant documents")
                if query_results['metadatas'][0]:
                    element_types = set(m.get('element_type', 'unknown')
                                      for m in query_results['metadatas'][0])
                    print(f"Element types: {', '.join(element_types)}")

            # Format context
            context = format_context_documents(query_results)

            # Generate
            if verbose and attempt == 0:
                print("\nStep 2: Generating BPMN XML workflow...")
            elif verbose:
                print(f"\nRetrying generation (attempt {attempt + 1})...")

            prompt = create_workflow_prompt(
                user_request=user_request,
                context_docs=context
            )

            # Add retry instructions
            if attempt > 0:
                prompt += f"\n\n🚨 PREVIOUS ATTEMPT {attempt} FAILED! Fix these:\n"
                prompt += "1. Copy ALL 5 namespaces exactly from the example\n"
                prompt += "2. Include <bpmn:sequenceFlow> in process section\n"
                prompt += "3. Include <bpmndi:BPMNPlane> wrapper in diagram\n"
                prompt += "4. Use di:waypoint not dc:Waypoint\n"
                prompt += "5. Use http://camunda.org not http://flowable.org\n"

            if attempt == 0:
                self._log_prompt(prompt, user_request)

            try:
                llm_response = self._call_llm(prompt=prompt, temperature=temperature)
                xml_output = self._extract_xml_from_response(llm_response)
                validation = self.validate_workflow(xml_output)

                if validation['valid']:
                    if verbose:
                        print("\n✅ Workflow generated and validated!")
                        print(f"XML length: {len(xml_output)} characters")
                        if attempt > 0:
                            print(f"✓ Success after {attempt + 1} attempts")

                    return {
                        'xml': xml_output,
                        'user_request': user_request,
                        'context_docs_count': len(query_results['documents'][0]),
                        'llm_model': self.llm_model,
                        'attempts': attempt + 1,
                        'validation_passed': True
                    }
                else:
                    if verbose:
                        print(f"\n❌ Validation failed (attempt {attempt + 1}):")
                        for issue in validation['issues']:
                            print(f"   • {issue}")

                    if attempt == max_retries - 1:
                        print(f"\n⚠️  Max retries reached. Returning with errors.")
                        return {
                            'xml': xml_output,
                            'user_request': user_request,
                            'attempts': attempt + 1,
                            'validation_passed': False,
                            'validation_issues': validation['issues']
                        }
            except Exception as e:
                print(f"❌ Error: {e}")
                if attempt == max_retries - 1:
                    raise


if __name__ == "__main__":
    generator = CamundaWorkflowGenerator()
    result = generator.generate_workflow("Create a workflow with a user task for approval")
    print("\n" + "=" * 60)
    print("Generated XML:")
    print("=" * 60)
    print(result['xml'])