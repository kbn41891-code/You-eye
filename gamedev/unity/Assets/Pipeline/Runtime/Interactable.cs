using System.Collections.Generic;
using UnityEngine;

namespace Pipeline
{
    /// <summary>Something the player can use. What it allows comes from the content pack.</summary>
    public class Interactable : MonoBehaviour
    {
        public CatalogueItem item;
        public static readonly List<Interactable> All = new List<Interactable>();

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        /// <summary>The nearest one within reach and roughly in front, or null.</summary>
        public static Interactable Nearest(Vector3 from, Vector3 forward, float reach)
        {
            Interactable best = null;
            float least = reach;
            foreach (var i in All)
            {
                if (i.item == null || i.item.actions == null || i.item.actions.Length == 0) continue;
                var to = i.Closest(from) - from;
                to.y = 0;
                float d = to.magnitude;
                if (d < least && (d < .4f || Vector3.Dot(to / d, forward) > .2f)) { best = i; least = d; }
            }
            return best;
        }

        public Vector3 Closest(Vector3 p)
        {
            var c = GetComponentInChildren<Collider>();
            return c ? c.bounds.ClosestPoint(p) : transform.position;
        }
    }
}
