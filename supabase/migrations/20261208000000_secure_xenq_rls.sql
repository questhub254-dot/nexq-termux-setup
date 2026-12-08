-- Security baseline for the existing XENQ tables expected by the client:
-- workspaces(id, owner_id, name, visibility),
-- projects(id, workspace_id, owner_id, name),
-- project_files(id, project_id, filename, content).
-- Apply in a reviewed Supabase migration after confirming the deployed columns.

DO $$
DECLARE
  policy_record record;
BEGIN
  -- Remove older permissive policies so they cannot OR-bypass this baseline.
  FOR policy_record IN
    SELECT tablename, policyname
    FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename IN ('workspaces', 'projects', 'project_files')
  LOOP
    EXECUTE format('DROP POLICY %I ON public.%I', policy_record.policyname, policy_record.tablename);
  END LOOP;
END
$$;

ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_files ENABLE ROW LEVEL SECURITY;

-- Anonymous and authenticated users may read public workspaces; only owners mutate.
CREATE POLICY xenq_workspaces_read ON public.workspaces
  FOR SELECT USING (visibility = 'public' OR owner_id = (SELECT auth.uid()));
CREATE POLICY xenq_workspaces_insert ON public.workspaces
  FOR INSERT WITH CHECK ((SELECT auth.uid()) IS NOT NULL AND owner_id = (SELECT auth.uid()));
CREATE POLICY xenq_workspaces_update ON public.workspaces
  FOR UPDATE USING (owner_id = (SELECT auth.uid()))
  WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY xenq_workspaces_delete ON public.workspaces
  FOR DELETE USING (owner_id = (SELECT auth.uid()));

-- Projects follow their workspace visibility for reads, but writes require ownership.
CREATE POLICY xenq_projects_read ON public.projects
  FOR SELECT USING (
    EXISTS (
      SELECT 1 FROM public.workspaces AS w
      WHERE w.id = projects.workspace_id
        AND (w.visibility = 'public' OR w.owner_id = (SELECT auth.uid()))
    )
  );
CREATE POLICY xenq_projects_insert ON public.projects
  FOR INSERT WITH CHECK (
    owner_id = (SELECT auth.uid())
    AND EXISTS (
      SELECT 1 FROM public.workspaces AS w
      WHERE w.id = projects.workspace_id AND w.owner_id = (SELECT auth.uid())
    )
  );
CREATE POLICY xenq_projects_update ON public.projects
  FOR UPDATE USING (
    owner_id = (SELECT auth.uid())
    AND EXISTS (
      SELECT 1 FROM public.workspaces AS w
      WHERE w.id = projects.workspace_id AND w.owner_id = (SELECT auth.uid())
    )
  ) WITH CHECK (
    owner_id = (SELECT auth.uid())
    AND EXISTS (
      SELECT 1 FROM public.workspaces AS w
      WHERE w.id = projects.workspace_id AND w.owner_id = (SELECT auth.uid())
    )
  );
CREATE POLICY xenq_projects_delete ON public.projects
  FOR DELETE USING (
    owner_id = (SELECT auth.uid())
    AND EXISTS (
      SELECT 1 FROM public.workspaces AS w
      WHERE w.id = projects.workspace_id AND w.owner_id = (SELECT auth.uid())
    )
  );

-- Public workspaces expose file reads only. All file mutations require both project
-- and workspace ownership, including upserts performed by the browser client.
CREATE POLICY xenq_project_files_read ON public.project_files
  FOR SELECT USING (
    EXISTS (
      SELECT 1
      FROM public.projects AS p
      JOIN public.workspaces AS w ON w.id = p.workspace_id
      WHERE p.id = project_files.project_id
        AND (w.visibility = 'public' OR w.owner_id = (SELECT auth.uid()))
    )
  );
CREATE POLICY xenq_project_files_insert ON public.project_files
  FOR INSERT WITH CHECK (
    EXISTS (
      SELECT 1
      FROM public.projects AS p
      JOIN public.workspaces AS w ON w.id = p.workspace_id
      WHERE p.id = project_files.project_id
        AND p.owner_id = (SELECT auth.uid())
        AND w.owner_id = (SELECT auth.uid())
    )
  );
CREATE POLICY xenq_project_files_update ON public.project_files
  FOR UPDATE USING (
    EXISTS (
      SELECT 1
      FROM public.projects AS p
      JOIN public.workspaces AS w ON w.id = p.workspace_id
      WHERE p.id = project_files.project_id
        AND p.owner_id = (SELECT auth.uid())
        AND w.owner_id = (SELECT auth.uid())
    )
  ) WITH CHECK (
    EXISTS (
      SELECT 1
      FROM public.projects AS p
      JOIN public.workspaces AS w ON w.id = p.workspace_id
      WHERE p.id = project_files.project_id
        AND p.owner_id = (SELECT auth.uid())
        AND w.owner_id = (SELECT auth.uid())
    )
  );
CREATE POLICY xenq_project_files_delete ON public.project_files
  FOR DELETE USING (
    EXISTS (
      SELECT 1
      FROM public.projects AS p
      JOIN public.workspaces AS w ON w.id = p.workspace_id
      WHERE p.id = project_files.project_id
        AND p.owner_id = (SELECT auth.uid())
        AND w.owner_id = (SELECT auth.uid())
    )
  );

-- Required by the app's project_id,filename upsert conflict target.
CREATE UNIQUE INDEX IF NOT EXISTS project_files_project_id_filename_key
  ON public.project_files (project_id, filename);

GRANT SELECT ON public.workspaces, public.projects, public.project_files TO anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.workspaces, public.projects, public.project_files FROM anon;
GRANT INSERT, UPDATE, DELETE ON public.workspaces, public.projects, public.project_files TO authenticated;
