using System;
using System.Collections.Generic;
using System.Linq;
using TwinRover.Sim.Core;
using Xunit;

// Every Core message type, for the tests that check each one against the
// connector. Add a Core message and Types fails until Count is raised, which
// is the reminder to add its MessageMap cases and a field test.
static class CoreMessages
{
    const int Count = 9;

    public static IReadOnlyList<Type> Types
    {
        get
        {
            var types = typeof(IRosMessage).Assembly.GetTypes()
                .Where(t => typeof(IRosMessage).IsAssignableFrom(t) && !t.IsInterface && !t.IsAbstract).ToList();
            Assert.Equal(Count, types.Count);
            return types;
        }
    }
}
