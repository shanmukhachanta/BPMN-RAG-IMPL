# Quick Start Guide - Camunda Workflow Generator

Get up and running in 5 minutes!

## Prerequisites Check

Before starting, ensure you have:

- [ ] Python 3.9 or higher
- [ ] Ollama installed
- [ ] At least 8GB RAM available
- [ ] 5GB free disk space (for models)

## Step-by-Step Setup

### 1. Install Ollama (if not already installed)

**macOS**:
```bash
brew install ollama
```

**Linux**:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows**: Download from https://ollama.com

### 2. Start Ollama

Open a terminal and run:
```bash
ollama serve
```

Keep this terminal open. Ollama needs to be running for the system to work.

### 3. Pull Required Models

Open a **new terminal** and run:

```bash
# Pull the LLM model (this will take a few minutes)
ollama pull llama3.1

# Pull the embedding model
ollama pull nomic-embed-text
```

**Expected download sizes**:
- `llama3.1`: ~4.7GB
- `nomic-embed-text`: ~274MB

### 4. Setup Python Environment

Navigate to the project directory and run:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

This will install all required Python packages.

### 5. Index the Documentation

Run the setup script to populate ChromaDB:

```bash
python3 setup_database.py
```

**What you'll see**:
```
============================================================
Camunda Documentation Indexing
============================================================

Step 1: Chunking documentation files...
Processed userTask.json: 15 chunks
Processed serviceTask.json: 15 chunks

Total chunks created: 30

Step 2: Initializing ChromaDB...
Initialized ChromaDB at: ./chroma_db
Using embedding model: nomic-embed-text

Step 3: Generating embeddings and indexing...
Processing chunk 5/30...
Processing chunk 10/30...
...
Added 30 chunks to collection 'camunda_docs'

Step 4: Verification
Collection Statistics:
  total_documents: 30
  element_types: {'user_task': 15, 'service_task': 15}

Setup Complete!
```

**Time**: 2-3 minutes depending on your hardware

### 6. Generate Your First Workflow!

Run the generator:

```bash
python3 generate_workflow.py
```

You'll see:
```
============================================================
Camunda Workflow Generator - Interactive Mode
============================================================

Describe the workflow you want to create.
Type 'quit' or 'exit' to stop.

------------------------------------------------------------

Your workflow request: 
```

**Try this request**:
```
Create a workflow with a user task for approval assigned to managers group and a service task to send email notification
```

**Expected output**:
```
============================================================
Camunda Workflow Generation Pipeline
============================================================

User Request: Create a workflow with a user task...

Step 1: Retrieving relevant documentation...
Retrieved 8 relevant documents
Element types: user_task, service_task

Step 2: Generating BPMN XML workflow...

Step 3: Workflow generated successfully!
XML length: 1847 characters

============================================================
Validation Results
============================================================
Valid: True
✓ No issues found

============================================================
Generated BPMN XML (Preview)
============================================================
<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"...

Save this workflow? (yes/no): 
```

Type `yes` to save the workflow!

## Verify It Works

### Check the Generated File

```bash
ls generated_workflows/
```

You should see a file like `workflow_20251015_123456.bpmn`

### Import to Camunda Modeler

1. Open Camunda Modeler
2. File → Open
3. Select the generated `.bpmn` file
4. You should see your workflow!

## Common Issues

### "Error: Connection refused"

**Problem**: Ollama is not running

**Solution**:
```bash
# In a separate terminal
ollama serve
```

### "Error: Model not found"

**Problem**: Models not downloaded

**Solution**:
```bash
ollama pull llama3.1
ollama pull nomic-embed-text
```

### "ModuleNotFoundError"

**Problem**: Dependencies not installed or venv not activated

**Solution**:
```bash
# Make sure venv is activated (you should see (venv) in prompt)
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### "Database not found"

**Problem**: Setup script not run

**Solution**:
```bash
python3 setup_database.py
```

## Next Steps

### Try More Complex Workflows

```bash
python3 generate_workflow.py
```

**Example requests**:

1. **Multi-step approval**:
   ```
   Create a workflow with user task for initial review assigned to reviewers group, 
   then user task for final approval assigned to managers, 
   then service task to publish document
   ```

2. **With retries and headers**:
   ```
   Build a workflow with service task to call payment API with 5 retries 
   and headers for timeout and endpoint configuration
   ```

3. **With forms**:
   ```
   Create user task with form definition formId='approval-form' 
   assigned to specific user john.doe
   ```

### Command Line Mode

For quick generation without interaction:

```bash
python3 generate_workflow.py "Create workflow with user task for approval"
```

The workflow will be generated and saved automatically.

### Add More BPMN Elements

Currently supports: User Task, Service Task

To add more (gateways, events, etc.):
1. Create `data/gateway.json` with documentation
2. Add to `setup_database.py` file list
3. Run `python3 setup_database.py --reset`

See [README.md](README.md) for detailed instructions.

### Try Different Models

For better quality, try `qwen2.5-coder`:

```bash
# Pull the model
ollama pull qwen2.5-coder

# Edit generate_workflow.py
# Change: LLM_MODEL = "qwen2.5-coder"
```

## Usage Tips

### Writing Good Requests

**Good** (specific, clear):
- "Create workflow with user task for document approval assigned to managers group"
- "Build order processing with user task for review, service task for payment, service task for email"

**Bad** (vague, unclear):
- "Make a workflow"
- "Do the approval thing"

### Saving Workflows

When prompted "Save this workflow?":
- Type `yes` or `y` to save
- Files saved to `generated_workflows/` directory
- Filename includes timestamp for uniqueness

### Viewing Full XML

When prompted "Show full XML?":
- Type `yes` to see complete XML in terminal
- Useful for copying directly

## Performance Expectations

**First generation**: 10-15 seconds (model loading)
**Subsequent generations**: 5-10 seconds

**Slow?** Try:
- Smaller model: `ollama pull mistral`
- Quantized model: `ollama pull llama3.1:q4_0`
- GPU acceleration (automatic if available)

## Getting Help

1. **Troubleshooting**: See [README.md](README.md) troubleshooting section
2. **Architecture**: See [ARCHITECTURE.md](ARCHITECTURE.md) for deep dive
3. **Code**: All modules have inline documentation

## Summary

You now have a working Camunda workflow generator! 🎉

**What you can do**:
- ✅ Generate BPMN workflows from natural language
- ✅ Create user tasks with assignments
- ✅ Create service tasks with configurations
- ✅ Save workflows for Camunda Modeler
- ✅ Validate generated XML

**Next**: Explore more complex workflows and add more BPMN elements!

---

**Need help?** Check the README.md or ARCHITECTURE.md for detailed documentation.
