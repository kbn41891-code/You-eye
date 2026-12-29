using System.IO;
using System.Linq;
using NUnit.Framework;
using Pipeline;
using Pipeline.EditorTools;
using UnityEditor;
using UnityEngine;

/// <summary>Run after "Import delivery": what arrived is really usable in Unity.</summary>
public class DeliveryTests
{
    const string Made = "Assets/Pipeline/Generated/";

    [Test]
    public void CatalogueReads()
    {
        var c = Catalogue.Parse("{\"packs\":[\"a\"],\"items\":[{\"id\":\"x\",\"actions\":[\"look\"],\"x\":1.5}]}");
        Assert.AreEqual(1.5f, c.items[0].x);
        Assert.IsTrue(c.items[0].Can("look"));
        Assert.IsFalse(c.items[0].Can("sit"));
    }

    [Test]
    public void EveryAssetBecameAPrefabOfTheRightSize()
    {
        foreach (var a in PipelineBuild.Delivered())
        {
            var p = AssetDatabase.LoadAssetAtPath<GameObject>(Made + a.id + ".prefab");
            Assert.IsNotNull(p, a.id);
            var o = Object.Instantiate(p);
            var h = o.GetComponentsInChildren<Renderer>().Max(r => r.bounds.max.y);
            Object.DestroyImmediate(o);
            Assert.That(h, Is.InRange(.02f, 12f), a.id + " has the wrong scale");
            if (a.kind == "character") Assert.That(h, Is.InRange(1.4f, 2.2f), a.id + " is not a person's height");
        }
    }

    [Test]
    public void PeopleKeepTheirMoves()
    {
        foreach (var a in PipelineBuild.Delivered().Where(a => a.kind == "character"))
        {
            var names = AssetDatabase.LoadAllAssetsAtPath(AssetRules.Incoming + a.id + ".fbx").OfType<AnimationClip>().Select(c => c.name).ToArray();
            foreach (var c in a.clips) Assert.Contains(c, names, a.id);
        }
    }

    [Test]
    public void SceneExists() => Assert.IsTrue(File.Exists(Made + "Main.unity"));
}
