# frozen_string_literal: true

# Resolves ZIP entry paths without allowing absolute paths or directory escape.
module ZipSafety
  def self.destination(root, entry_name)
    raise ArgumentError, 'empty ZIP entry name' if entry_name.nil? || entry_name.empty?
    raise ArgumentError, 'unsafe ZIP entry path' if entry_name.include?("\\")
    raise ArgumentError, 'unsafe ZIP entry path' if entry_name.match?(/\A(?:[A-Za-z]:|\/|\\\\)/)

    root_path = File.expand_path(root)
    target = File.expand_path(entry_name, root_path)
    prefix = "#{root_path}#{File::SEPARATOR}"
    raise ArgumentError, 'ZIP entry escapes extraction root' unless target.start_with?(prefix)

    target
  end
end
