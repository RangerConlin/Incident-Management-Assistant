import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../../../api/endpoints";
import type { WorkAssignment, WorkAssignmentResourceRequirement } from "../../../api/types";

// Mirrors the desktop app's WorkAssignmentRepository.create_logistics_request_from_requirement
// priority mapping (apps/desktop/.../work_assignment_repository.py) so a requirement's
// WA-style priority lands on the same logistics urgency on both clients.
const LOGISTICS_PRIORITY_MAP: Record<string, string> = {
  Low: "ROUTINE",
  Normal: "ROUTINE",
  High: "HIGH",
  Urgent: "IMMEDIATE",
};

const POLL_FLOOR_MS = 20_000;
// NOTE: work_assignments.py writes directly to its raw Mongo collection
// instead of a BaseRepository subclass (same hard-rule violation
// operational_periods.py had, flagged separately), so it never broadcasts
// over the incident WebSocket -- this collection only ever updates via the
// poll floor below, never live.
const COLLECTION = "work_assignments";

export function useWorkAssignments(incidentId: string) {
  return useQuery({
    queryKey: ["incident", incidentId, COLLECTION],
    queryFn: () => api.listWorkAssignments(incidentId),
    refetchInterval: POLL_FLOOR_MS,
  });
}

export function useWorkAssignmentDetail(incidentId: string, waId: number) {
  return useQuery({
    queryKey: ["incident", incidentId, COLLECTION, waId],
    queryFn: () => api.getWorkAssignment(incidentId, waId),
    refetchInterval: POLL_FLOOR_MS,
  });
}

function useInvalidateWorkAssignments(incidentId: string) {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: ["incident", incidentId, COLLECTION] });
}

export function useCreateWorkAssignment(incidentId: string) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: async (body: Record<string, unknown>) => {
      const created = await api.createWorkAssignment(incidentId, body);
      // Request Safety/OSC/PSC/LSC sign-off immediately — the approvals
      // engine notifies each resolved role as soon as its step activates,
      // so creating the assignment is what puts it on their radar. Best
      // effort: a failure here shouldn't block the assignment existing.
      try {
        await api.startApproval(incidentId, "work_assignment", String(created.id));
      } catch {
        // ignored — the Approvals tab's "Request Sign-offs" covers retry
      }
      return created;
    },
    onSuccess: invalidate,
  });
}

export function useUpdateWorkAssignment(incidentId: string) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: ({ waId, body }: { waId: number; body: Record<string, unknown> }) =>
      api.updateWorkAssignment(incidentId, waId, body),
    onSuccess: invalidate,
  });
}

export function useArchiveWorkAssignment(incidentId: string) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (waId: number) => api.archiveWorkAssignment(incidentId, waId),
    onSuccess: invalidate,
  });
}

export function useCloneWorkAssignment(incidentId: string) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (waId: number) => api.cloneWorkAssignment(incidentId, waId),
    onSuccess: invalidate,
  });
}

export function useAddWorkAssignmentResource(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (body: Record<string, unknown>) => api.addWorkAssignmentResource(incidentId, waId, body),
    onSuccess: invalidate,
  });
}

export function useRemoveWorkAssignmentResource(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (reqId: number) => api.removeWorkAssignmentResource(incidentId, waId, reqId),
    onSuccess: invalidate,
  });
}

export function useCreateResourceRequestFromRequirement(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: async ({
      wa,
      requirement,
      createdById,
    }: {
      wa: WorkAssignment;
      requirement: WorkAssignmentResourceRequirement;
      createdById?: string;
    }) => {
      const outstanding = Math.max(requirement.quantity_required - requirement.quantity_assigned, 0) || requirement.quantity_required;
      const description = requirement.capability_text
        ? `${requirement.resource_type_text} (${requirement.capability_text})`
        : requirement.resource_type_text;
      const title = `${wa.assignment_number} ${wa.assignment_name} - ${requirement.resource_type_text}`.replace(/^[\s-]+|[\s-]+$/g, "");
      const request = await api.createResourceRequest(incidentId, {
        title,
        requesting_section: "Operations",
        priority: LOGISTICS_PRIORITY_MAP[requirement.priority] ?? "ROUTINE",
        justification: requirement.source_note || requirement.notes || `Resource requirement for strategy ${wa.assignment_number}`,
        status: "DRAFT",
        created_by_id: createdById,
        items: [
          {
            kind: "SUPPLY",
            description,
            quantity: outstanding,
            unit: requirement.unit || "unit",
          },
        ],
      });
      await api.updateWorkAssignmentResource(incidentId, waId, requirement.id, {
        logistics_request_id: request.id,
      });
      return request;
    },
    onSuccess: invalidate,
  });
}

export function useAssignWorkAssignmentResource(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: ({ reqId, body }: { reqId: number; body: Record<string, unknown> }) =>
      api.assignWorkAssignmentResource(incidentId, waId, reqId, body),
    onSuccess: invalidate,
  });
}

export function useRemoveWorkAssignmentAssignment(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: ({ reqId, assignmentId }: { reqId: number; assignmentId: number }) =>
      api.removeWorkAssignmentAssignment(incidentId, waId, reqId, assignmentId),
    onSuccess: invalidate,
  });
}

export function useLinkWorkAssignmentTask(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (body: Record<string, unknown>) => api.linkWorkAssignmentTask(incidentId, waId, body),
    onSuccess: invalidate,
  });
}

export function useUnlinkWorkAssignmentTask(incidentId: string, waId: number) {
  const invalidate = useInvalidateWorkAssignments(incidentId);
  return useMutation({
    mutationFn: (linkId: number) => api.unlinkWorkAssignmentTask(incidentId, waId, linkId),
    onSuccess: invalidate,
  });
}
