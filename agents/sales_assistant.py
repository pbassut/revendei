product_identifier_agent = get_product_identifier_agent(model_id="claude-haiku-4-5-20251001")
category_finder_agent = get_category_finder_agent()
output_generator_agent = get_output_generator_agent()

sell_product_workflow = Workflow(
    name="Sell Product Workflow",
    description="Post a product to sell on marketplaces",
    db=SqliteDb(
        session_table="workflow_session",
        db_file="tmp/workflow.db",
    ),
    steps=[category_finder_agent, product_identifier_agent, output_generator_agent],
)


def run_workflow(run_output: RunOutput) -> None:
    """Post-hook to validate output length."""
    sell_product_workflow.run(input=run_output.content, images=run_output.images)
