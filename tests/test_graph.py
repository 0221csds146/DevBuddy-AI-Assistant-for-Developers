from devbuddy.graph import supervisor,workflow
def test_debug_route():assert supervisor({'question':'Traceback: ValueError when running Python'})['selected_mode']=='Debugging'
def test_review_route():assert supervisor({'question':'Review my code for security'})['selected_mode']=='Code review'
def test_graph_compiles():assert workflow is not None
