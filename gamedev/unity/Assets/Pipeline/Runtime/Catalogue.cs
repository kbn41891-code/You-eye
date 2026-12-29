using System;
using UnityEngine;

namespace Pipeline
{
    /// <summary>The content list the pipeline delivers (Incoming/catalogue.json). Field names match gdp/content.py.</summary>
    [Serializable]
    public class CatalogueItem
    {
        public string id, pack, name, kind, asset, move, text;
        public string[] actions;
        public float x, y, z, turn;
        public bool player;

        public bool Can(string action) => actions != null && Array.IndexOf(actions, action) >= 0;
    }

    [Serializable]
    public class Catalogue
    {
        public string[] packs;
        public CatalogueItem[] items;

        public static Catalogue Parse(string json)
        {
            var c = JsonUtility.FromJson<Catalogue>(json);
            if (c == null || c.items == null) throw new FormatException("the catalogue has no items");
            return c;
        }
    }

    [Serializable]
    public class DeliveredAsset
    {
        public string id, kind;
        public string[] clips;
        public float walk, run; // metres a second the feet were recorded at
    }

    [Serializable]
    public class Delivery
    {
        public DeliveredAsset[] assets;
    }
}
