import argparse,subprocess,sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--version',required=True); p.add_argument('--acceptance-scope',choices=('project','all'),default='all'); a=p.parse_args()
def run(s,*args):
    subprocess.run([sys.executable,str(root/'scripts'/s),*args],cwd=root,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),check=True)
for s in ('verify_engine_pin.py','validate_runtime_distribution_registry.py','test_ci_release_workflows.py','lint_gpt_project.py','test_model_schema.py','test_ldraw_catalog.py','test_ldraw_export.py','test_renderer_handoff.py','test_static_model_validation.py','test_build_sequence.py','test_group_build_steps.py','test_construction_strategy.py','test_requirement_interpretation.py','test_failure_handling.py','test_end_to_end.py','test_geometry_validation.py','test_connection_profiles.py','test_dev016d1a_rectangles.py','test_dev016d_bottom_receivers.py','test_dev016d_multilevel_seats.py','test_dev016d_catalog_contract.py','test_dev016d_receiver_compiler.py','test_dev016d_generated_runtime.py','test_dev016d_stud_supplier_compiler.py','test_dev016d_oriented_graph.py','test_shadow_connector_reader.py','test_shadow_stud_pilot.py','test_dev016b_stud_compiler.py','test_dev016b_bottom_seats.py','test_dev016b_oriented_seats.py','test_dev016c_wheel_family.py','test_dev016c_centered_wheels.py','test_dev016c_technic_pins.py','test_dev016c_technic_axles.py','test_dev016c_bar_clips.py','test_dev016c_hinges.py','test_dev016c_verify_replay.py','dev016d_mechanical_seats.py','dev016d_mechanical_graph.py','dev016d_mechanical_acceptance.py','test_dev016d_mechanical_runtime.py','dev016d_complex_receivers.py','dev016d_geometry_mouths.py','dev016d_metadata_diagnostics.py','dev016d_affine_connectors.py','dev016d_variant_identity.py','dev016d_weighted_mechanical_gaps.py','dev016d_rigid_axle_study.py','dev016d_round_receiver_study.py','test_dev016d_identity_runtime.py','test_dev016d_complex_runtime.py','test_wheel_kit.py','test_assembly_graph.py','test_sequence_connectivity.py','test_buildability_gate.py','test_studio_compatibility.py','run_evals.py'): run(s)
run('test_dev017b_construction_contract.py')
run('test_dev017c_use_cases.py')
run('test_dev017d_state_renderer.py')
run('validate_catalog.py','catalog/catalog.json')
run('prepare_lego_runtime.py'); run('prepare_lego_runtime.py','--check')
run('project_hygiene.py','--project-root','.','--mode','final')
run('build_distributions.py','--project-root','.','--version',a.version)
run('validate_distributions.py','--project-root','.')
run('verify_release_artifacts.py','--version',a.version)
run('test_migrated_runtime_packages.py','--version',a.version)

run('test_engine_package.py','--version',a.version)

run('test_engine_handoff.py','--version',a.version)

run('test_reference_acceptance.py','--version',a.version,'--scope',a.acceptance_scope)
