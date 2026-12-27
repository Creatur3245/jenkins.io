require 'minitest/autorun'
require 'tmpdir'
require_relative '../scripts/zip_safety'

class ZipSafetyTest < Minitest::Test
  def test_accepts_nested_relative_path
    Dir.mktmpdir do |root|
      target = ZipSafety.destination(root, 'folder/file.txt')
      assert_equal File.join(root, 'folder', 'file.txt'), target
    end
  end

  def test_rejects_parent_traversal
    Dir.mktmpdir do |root|
      assert_raises(ArgumentError) { ZipSafety.destination(root, '../outside.txt') }
    end
  end

  def test_rejects_absolute_and_windows_paths
    Dir.mktmpdir do |root|
      assert_raises(ArgumentError) { ZipSafety.destination(root, '/tmp/outside.txt') }
      assert_raises(ArgumentError) { ZipSafety.destination(root, 'C:\\outside.txt') }
    end
  end
end
